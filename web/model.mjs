import { located } from "./map-model.mjs";
export function normalise(value) {
  return String(value ?? '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('en-CA');
}
export function searchTokens(value) {
  return normalise(value).trim().split(/\s+/).filter(Boolean);
}
export function recordText(record) {
  return normalise([record.t, record.s, record.a, record.k, ...(record.d || []).flat()].join(' '));
}
export function matches(record, query) {
  const text = record._search || recordText(record);
  return searchTokens(query).every(token => text.includes(token));
}

export function mapUrl(point) {
  if (!Array.isArray(point) || point.length !== 2) return null;
  const [lat, lon] = point;
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`;
}


// Great-circle distance between two catalogue coordinates, using a mean Earth radius.
function separation([lat1, lon1], [lat2, lon2]) {
  const rad = Math.PI / 180;
  const a = Math.sin((lat2 - lat1) * rad / 2) ** 2 +
    Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin((lon2 - lon1) * rad / 2) ** 2;
  return 2 * 6371000 * Math.asin(Math.min(1, Math.sqrt(a)));
}

export function nearest(records, origin, limit = 4) {
  if (!located(origin)) return [];
  return records.filter(row => row !== origin && located(row))
    .map(row => ({row, metres: separation(origin.point, row.point)}))
    .sort((a,b) => a.metres - b.metres)
    .slice(0, limit);
}

export function distanceLabel(metres) {
  if (metres === 0) return 'Same pin';
  if (metres < 10) return '< 10 m';
  if (metres < 995) return Math.round(metres / 10) * 10 + ' m';
  return (metres / 1000).toFixed(1) + ' km';
}
