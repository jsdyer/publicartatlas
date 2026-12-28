import { located } from './map-model.mjs';

// An exact coordinate pair in the saved catalogue, independent of map zoom.
export function pinRound(example) {
  const { id, label, records, decoys, query, district } = example;
  const ids = new Set(), buckets = new Map();
  for (const record of records) {
    if (!located(record) || !record.id || ids.has(record.id)) return null;
    ids.add(record.id);
    const key = record.point.join(', ');
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push(record);
  }
  const total = records.length, answer = buckets.size;
  if (total < 3) return null;
  const groups = Array.from(buckets, ([point, rows]) => ({
    point, rows:rows.sort((a,b) => a.title.localeCompare(b.title, 'en-CA') || Number(a.id) - Number(b.id))
  }))
    .sort((a, b) => b.rows.length - a.rows.length || a.point.localeCompare(b.point))
    .map((group, i) => ({...group, pin:i + 1}));
  // A changed source count can make a previous decoy impossible or correct.
  const choices = [answer];
  for (const n of [...decoys, 1, total, Math.ceil(total / 2)]) {
    if (choices.length === 3) break;
    if (Number.isInteger(n) && n >= 1 && n <= total && !choices.includes(n)) choices.push(n);
  }
  const search = new URLSearchParams({area:'Ottawa', q:query || ''});
  if (district) search.set('district', district);
  return { id, label, groups, total, answer, choices:choices.sort((a,b) => a-b),
    url:'?' + search, key:query || district };
}

export function pinSelection(hash, search, rounds) {
  const params = new URLSearchParams(search);
  const request = new URLSearchParams(hash.slice(1));
  if (['q','district','area'].some(k => params.has(k)) || !rounds.length) return null;
  const round = !hash ? rounds[0] : rounds.find(r => r.id === request.get('pins'));
  if (!round) return null;
  return { round, reveal:request.get('view') === 'answer', record:request.get('record') };
}

export function pinHash(round, reveal, record) {
  const hash = new URLSearchParams({pins:round.id, view:reveal ? 'answer' : 'play'});
  if (reveal && record) hash.set('record', record);
  return '#' + hash;
}
