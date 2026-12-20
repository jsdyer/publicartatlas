import test from 'node:test';
import assert from 'node:assert/strict';
import { mapUrl, matches, normalise, nearest, distanceLabel } from '../web/model.mjs';
test('matches all terms regardless of case and accent', () => {
  const row = { t: 'Montréal Public Art', s: 'Patrick Coutu', a: 'Montréal', k: 'Source', d: [] };
  assert.equal(matches(row, 'montreal coutu'), true);
  assert.equal(matches(row, 'montreal toronto'), false);
  assert.equal(matches(row, ''), true);
});
test('treats markup as plain searchable text', () => {
  assert.equal(matches({ t: '<img>', d: [] }, '<img>'), true);
  assert.equal(normalise('Québec'), 'quebec');
});

test('maps only usable published coordinates', () => {
  assert.equal(mapUrl([43.64, -79.39]), 'https://www.openstreetmap.org/?mlat=43.64&mlon=-79.39#map=17/43.64/-79.39');
  for (const point of [undefined, [91, 1], [1, NaN], ['1', '2']]) assert.equal(mapUrl(point), null);
});

test('nearby pins exclude the starting record, keep co-located stops and skip invalid geometry', () => {
  const start = { point: [49,-123] }, same = { point: [49,-123] };
  const near = { point: [49,-122.99] }, farther = { point: [49.01,-123] };
  const city = [start, farther, {}, {point:[0,0]}, near, same];
  const result = nearest(city, start);
  assert.deepEqual(result.map(item => item.row), [same, near, farther]);
  assert.deepEqual(result.map(item => distanceLabel(item.metres)), ['Same pin','730 m','1.1 km']);
  assert.deepEqual(nearest(city, start, 1), [{row:same,metres:0}]);
  assert.deepEqual(nearest(city, {point: [-123,49]}), []);
  assert.equal(distanceLabel(2.4), '< 10 m');
  assert.equal(city[1], farther);
});
