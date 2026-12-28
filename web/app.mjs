import { addMapLinks, resetMap, updateMap } from './atlas-map.mjs';
import { matches, recordText, nearest, distanceLabel } from './model.mjs?v=plaza';
import { located } from './map-model.mjs';
const byId = id => document.getElementById(id);
const elements = { group: byId('group'), district: byId('district'), query: byId('query'), status: byId('status'), results: byId('results'), more: byId('more') };
const params = new URLSearchParams(location.search);
let config, index, selectedGroup, records = [], matched = [], visible = 30, requestNumber = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}
const gallery = byId('gallery');
const trail = [];
function visit(record) {
  trail.push(record);
  byId('gallery-city').textContent = selectedGroup.name;
  byId('back-art').hidden = trail.length < 2;
  const stop = renderCard(record, true, true);
  const heading = stop.querySelector('h3');
  heading.id = 'art-title';
  heading.tabIndex = -1;
  byId('stop').replaceChildren(stop);
  const neighbours = nearest(records, record);
  const list = byId('neighbours');
  list.replaceChildren();
  const note = neighbours.length
    ? 'Closest published pins across the entire city collection. Approximate straight-line distances. Check access and status before visiting.'
    : (located(record) ? 'No other mapped records in this city.' : 'This record has no usable coordinates for finding nearby works.');
  byId('distance-note').textContent = note;
  for (const { row, metres } of neighbours) {
    const item = element('li');
    const button = element('button');
    button.type = 'button';
    const label = element('span');
    label.append(element('strong', row.t), element('small', row.s));
    button.append(label, element('span', distanceLabel(metres), 'distance'));
    button.addEventListener('click', () => visit(row));
    item.append(button);
    list.append(item);
  }
  if (!gallery.open) gallery.showModal();
  heading.focus({preventScroll:true});
  gallery.scrollTop = 0;
}
byId('close-art').addEventListener('click', () => gallery.close());
gallery.addEventListener('close', () => { trail.length = 0; });
byId('back-art').addEventListener('click', () => {
  if (trail.length < 2) return;
  trail.pop();
  visit(trail.pop());
});
byId('shuffle').addEventListener('click', () => {
  if (matched.length) visit(matched[Math.floor(Math.random() * matched.length)]);
});
byId('clear').addEventListener('click', () => {
  elements.query.value = '';
  elements.district.value = '';
  visible = 30;
  render();
  elements.query.focus();
});
byId('browse-list').addEventListener('click', () => {
  elements.results.focus({ preventScroll:true });
  elements.results.scrollIntoView({ block:'start' });
});
function renderCard(record, insideMap = false, featured = false) {
  const card = element('article', '', 'record');
  card.append(element('h3', record.t));
  if (!record.d?.some(([key, value]) => key === 'Artist' && value === record.s)) {
    card.append(element('p', record.s));
  }
  const list = document.createElement('dl');
  for (const [label, value] of record.d || []) list.append(element('dt', label), element('dd', value));
  card.append(list);
  try {
    const destination = new URL(record.l);
    if (destination.protocol === 'https:') {
      const link = element('a', 'Original source');
      link.href = destination.href;
      link.rel = 'noopener';
      card.append(link);
    }
  } catch { /* An invalid source URL is omitted. */ }
  addMapLinks(card, record, insideMap);
  if (!featured && located(record)) {
    const near = element('button', 'Explore nearby →', 'near');
    near.type = 'button';
    near.setAttribute('aria-haspopup', 'dialog');
    near.setAttribute('aria-label', 'Explore nearby — ' + record.t);
    near.addEventListener('click', () => visit(record));
    card.append(near);
  }
  return card;
}
function render(more = false) {
  if (!selectedGroup) return;
  const district = elements.district.value;
  matched = records.filter(record => (!district || record.a === district) && matches(record, elements.query.value));
  const share = new URL(location.pathname, location.origin);
  share.searchParams.set('area', selectedGroup.code);
  share.searchParams.set('q', elements.query.value.trim());
  if (district) share.searchParams.set('district', district);
  byId('share').href = share;
  byId('share').hidden = false;
  elements.results.replaceChildren();
  for (const record of matched.slice(0, visible)) {
    elements.results.append(renderCard(record));
  }
  if (!more) updateMap(matched, `${selectedGroup.name} · Catalogue retrieved ${selectedGroup.retrieved || index.retrieved}. Published locations may be approximate. Check access before visiting.`, renderCard);
  const noun = matched.length === 1 ? 'record' : 'records';
  elements.status.textContent = `${matched.length.toLocaleString('en-CA')} matching ${noun} in ${selectedGroup.name}. Showing ${Math.min(visible, matched.length).toLocaleString('en-CA')}.`;
  elements.more.hidden = matched.length <= visible;
  byId('clear').disabled = !district && !elements.query.value;
  byId('shuffle').disabled = byId('browse-list').disabled = !matched.length;
  byId('browse-list').textContent = 'View ' + matched.length.toLocaleString('en-CA') + (matched.length === 1 ? ' result ↓' : ' results ↓');
}
async function loadGroup(group, district = '') {
  resetMap();
  if (gallery.open) gallery.close();
  byId('clear').disabled = byId('shuffle').disabled = byId('browse-list').disabled = true;
  byId('browse-list').textContent = 'View results ↓';
  const request = ++requestNumber;
  selectedGroup = null;
  byId('share').hidden = true;
  elements.district.disabled = true;
  elements.district.replaceChildren(new Option('All', ''));
  byId('district-label').textContent = group.areaLabel;
  byId('city-note').textContent = `${config.city_notes?.[group.code] || ''} Catalogue retrieved ${group.retrieved || index.retrieved}.`;
  const suggestions = byId('suggestions');
  suggestions.hidden = true;
  suggestions.replaceChildren();
  elements.status.textContent = `Loading ${group.name}…`;
  elements.results.replaceChildren();
  elements.more.hidden = true;
  try {
    const response = await fetch(new URL(`./data/${group.file}`, import.meta.url));
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (request !== requestNumber) return;
    if (!Array.isArray(data)) throw new Error('Unexpected data format');
    selectedGroup = group;
    elements.group.value = group.code;
    const areas = [...new Set(data.map(record => record.a).filter(area => area && area !== group.name))];
    for (const area of areas.sort((a, b) => a.localeCompare(b, 'en-CA'))) {
      elements.district.add(new Option(area, area));
    }
    elements.district.value = areas.includes(district) ? district : '';
    elements.district.disabled = !areas.length;
    records = data.map(record => ({ ...record, _search: recordText(record) }));
    for (const [, title, city, query, area = ''] of config.examples || []) {
      if (city !== group.code) continue;
      const link = element('a', query || area);
      link.title = title;
      const search = new URLSearchParams({ area: city, q: query });
      if (area) search.set('district', area);
      link.href = `?${search}`;
      suggestions.append(suggestions.childElementCount ? ' · ' : 'Try ', link);
      suggestions.hidden = false;
    }
    visible = 30;
    render();
  } catch (error) {
    if (request === requestNumber) elements.status.textContent = `Could not load ${group.name}. Check your connection and select the place again.`;
  }
}
elements.group.addEventListener('change', () => {
  const group = index.groups.find(item => item.code === elements.group.value);
  elements.query.value = '';
  loadGroup(group);
});
elements.district.addEventListener('change', () => { visible = 30; render(); });
elements.query.addEventListener('input', () => { visible = 30; render(); });
elements.more.addEventListener('click', () => { visible += 30; render(true); });
try {
  const [configResponse, indexResponse] = await Promise.all([fetch(new URL('./config.json', import.meta.url)), fetch(new URL('./data/index.json', import.meta.url))]);
  if (!configResponse.ok || !indexResponse.ok) throw new Error('The catalogue could not be loaded');
  [config, index] = await Promise.all([configResponse.json(), indexResponse.json()]);
  byId('inventory').textContent = index.groups.length + ' cities · ' + index.count.toLocaleString('en-CA') + ' records';
  byId('source-note').textContent = config.source_note;
  byId('credit').textContent = config.credit;
  byId('edition').textContent = `${index.count.toLocaleString('en-CA')} records. ${index.groups.length} cities. Most recent collection retrieved ${index.retrieved}. Each city shows its own date.`;
  document.querySelector('label[for="group"]').textContent = config.label;
  document.querySelector('label[for="query"]').textContent = config.search;
  const provinces = new Map();
  for (const group of [...index.groups].sort((a, b) => (a.province || '').localeCompare(b.province || '') || a.name.localeCompare(b.name))) {
    if (group.province && !provinces.has(group.province)) {
      const options = element('optgroup');
      options.label = group.province;
      provinces.set(group.province, options);
      elements.group.append(options);
    }
    (provinces.get(group.province) || elements.group).append(new Option(`${group.name} (${group.count})`, group.code));
  }
  for (const [title, url] of config.related) { const link = element('a', title); link.href = url; byId('related').append(link); }
  elements.query.value = params.get('q') ?? (params.has('area') ? '' : config.default_query);
  const initial = index.groups.find(group => group.code === (params.get('area') || config.default_group)) || index.groups[0];
  await loadGroup(initial, params.get('district'));
  // Dynamically loaded results may not exist when the browser follows the hash.
  const id = new URLSearchParams(location.hash.slice(1)).get('inventory');
  if (id && selectedGroup?.code === 'Ottawa') {
    const pos = matched.findIndex(row => row.d?.some(([key, value]) =>
      key === 'Inventory ID' && String(value) === id));
    if (pos >= 0) {
      if (pos >= visible) {
        visible = pos + 1;
        render(true);
      }
      const card = elements.results.children[pos];
      card.tabIndex = -1;
      card.classList.add('picked-record');
      card.focus({preventScroll:true});
      card.scrollIntoView({block:'start'});
    }
  } else if (location.hash === '#results' && matched.length) {
    elements.results.focus({preventScroll:true});
    elements.results.scrollIntoView({block:'start'});
  }
} catch (error) {
  elements.status.textContent = 'The data catalogue could not be loaded. Reload the page to try again.';
}
