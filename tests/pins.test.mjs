import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { pinHash, pinRound, pinSelection } from '../web/pin-model.mjs';
import { matches } from '../web/model.mjs';

const data = file => JSON.parse(readFileSync(new URL('../web/' + file, import.meta.url)));
const inventory = data('data/ottawa.json');
const rounds = data('config.json').pin_examples.map(example => {
  const records = inventory.filter(row => (!example.district || example.district === row.a)
    && matches(row, example.query)).map(row => ({
      id:Object.fromEntries(row.d)['Inventory ID'], title:row.t, point:row.point
    }));
  return pinRound({...example, records});
});

test('The catalogue search leads back to 30 distinct Ottawa rack IDs at two saved points', () => {
  const r = rounds.find(r => r.id === 'ottawa');
  assert.deepEqual(r.choices, [2,15,30]);
  assert.equal(r.url, '?area=Ottawa&q=Bicycle+Racks');
  assert.equal(r.total, 30);
  assert.deepEqual(r.groups.map(g => g.rows.length), [21,9]);
  assert.equal(new Set(r.groups.flatMap(g => g.rows.map(row => row.id))).size, r.total);
  assert.equal(r.groups[0].rows[0].id, '462');
  assert.equal(r.groups[0].rows[1].id, '454');
  assert.equal(r.groups.flatMap(g => g.rows).filter(r => r.title.endsWith('Untitled')).length, 28);
  for (const round of rounds) {
    assert.ok(round.choices.includes(round.answer));
    assert.equal(new Set(round.choices).size, 3);
  }
});

test('A new example can change the count, even if some decoys are outdated', () => {
  const records = Array.from({length:32}, (_, i) => ({
    id:String(i), title:'Test', point:[45, -76 + (i % 4) / 1000000]
  }));
  const example = { id:'new', district:'Test', decoys:[4,50], records };
  const round = pinRound(example);
  assert.equal(round.answer, 4);
  assert.deepEqual(round.choices, [1,4,32]);
  assert.equal(new URLSearchParams(round.url).get('district'), 'Test');
  assert.equal(pinRound({...example, records:[...records, records[0]]}), null);
  assert.equal(pinRound({...example, records:[...records, {id:'new',point:null}]}), null);
});

test('Play and shared answers preserve the picked record and respect existing deep links', () => {
  const r = rounds[0];
  assert.equal(pinSelection('', '', rounds).round, r);
  for (const url of ['?q=Racks', '?district=York','?area=Surrey']) {
    assert.equal(pinSelection('', url, rounds), null);
  }
  assert.equal(pinSelection('#results', '', rounds), null);
  assert.equal(pinSelection('#pins=missing&view=play', '', rounds), null);
  assert.equal(pinHash(r, false, '454'), '#pins=ottawa&view=play');
  const answer = pinHash(r, true, '454');
  assert.equal(answer, '#pins=ottawa&view=answer&record=454');
  assert.deepEqual(pinSelection(answer, '', rounds), { round:r, reveal:true, record:'454' });
});
