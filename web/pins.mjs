import { pinRound, pinSelection, pinHash } from './pin-model.mjs';

const byId = id => document.getElementById('pin-' + id);
const panel = document.getElementById('pins');
const payload = JSON.parse(byId('data').textContent);
const rounds = payload.rounds.map(pinRound).filter(Boolean);
const initial = pinSelection(location.hash, location.search, rounds);
if (initial) start(initial);

function element(tag, text) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
}

function start(initial) {
  let round = initial.round, revealed, tiles, active;
  const title = byId('question'), result = byId('result');
  const chart = byId('chart'), open = byId('open');
  const copy = byId('copy'), next = byId('next');
  const date = new Date(payload.retrieved + 'T00:00:00Z').toLocaleDateString('en-CA', {
    day:'numeric', month:'short', year:'numeric', timeZone:'UTC'
  });
  byId('source').querySelector('summary').textContent = 'Ottawa inventory · retrieved ' + date;
  byId('city-source').href = payload.source;

  function state(write = true) {
    const hash = pinHash(round, revealed, active ? tiles[active].record.id : null);
    copy.textContent = revealed ? 'Copy result' : 'Copy challenge';
    if (write) history.replaceState(null, '', hash);
    return hash;
  }

  function inspect(i, write = true) {
    active = (i + tiles.length) % tiles.length;
    const {record, group} = tiles[active];
    for (const tile of tiles) tile.button.setAttribute('aria-pressed', String(tile.record === record));
    const name = record.title.replace(/^Bank Street North, Public Art Bicycle Racks: /, '');
    byId('detail').replaceChildren(
      element('small', `Pin ${group.pin} · Inventory #${record.id}`),
      element('h3', name),
      element('span', group.point)
    );
    byId('record').textContent = 'Open #' + record.id + ' →';
    byId('record').href = round.url + '#inventory=' + encodeURIComponent(record.id);
    state(write);
  }

  function showRecords(requested, write) {
    tiles = [];
    chart.replaceChildren();
    for (const group of round.groups) {
      const block = element('div'), key = element('p'), marks = element('div');
      key.append(element('b', 'Pin ' + group.pin), ' ', element('span',
        group.rows.length + (group.rows.length === 1 ? ' record' : ' records')));
      marks.className = 'pin-marks';
      for (const record of group.rows) {
        const button = element('button'), idx = tiles.length;
        button.type = 'button';
        button.setAttribute('aria-controls', 'pin-detail');
        button.setAttribute('aria-label', `Pin ${group.pin}, ${record.title}, inventory ${record.id}`);
        button.title = record.title + ' · #' + record.id;
        button.style.setProperty('--step', Math.min(idx, 18));
        button.append(element('i'), record.id);
        button.addEventListener('click', () => {
          inspect(idx);
          byId('lookup').scrollIntoView({block:'nearest'});
        });
        tiles.push({ button, record, group });
        marks.append(button);
      }
      block.append(key, marks);
      chart.append(block);
    }
    inspect(Math.max(0, tiles.findIndex(({record}) => record.id === requested)), write);
  }

  function draw(answer, guess, requested, write = true) {
    revealed = answer;
    active = 0;
    const racks = round.id === 'ottawa';
    const pins = round.answer + (round.answer === 1 ? ' map pin' : ' map pins');
    const nextRound = rounds[(rounds.indexOf(round) + 1) % rounds.length];
    panel.hidden = false;
    panel.classList.toggle('racks', racks);
    panel.classList.toggle('revealed', answer);
    byId('site').textContent = 'Ottawa · ' + round.label;
    title.textContent = answer
      ? (racks ? 'Bank Street bike racks' : round.label)
      : `${round.total} ${racks ? 'bike rack' : 'art'} records. How many map pins?`;
    result.hidden = byId('lookup').hidden = byId('again').hidden = chart.hidden = !answer;
    next.hidden = !answer || rounds.length < 2;
    byId('art').hidden = byId('play').hidden = answer;
    byId('method').textContent = `Find “${round.key}” in the Public Art layer. Count the distinct coordinate pairs stored for the ${round.total} inventory IDs. Illustrations are symbolic.`;
    open.href = round.url + '#results';
    open.textContent = `See all ${round.total} records →`;
    next.textContent = 'Next · ' + nextRound.label + ' →';
    if (answer) {
      const feedback = guess == null ? '' : guess === round.answer ? 'Correct! ' : `You picked ${guess}. `;
      result.replaceChildren(
        element('strong', `${pins} · ${round.total} records`),
        element('p', feedback + 'Each pin marks a pair of catalogue coordinates. The works may be farther apart.'),
        element('b', racks ? 'Pick a rack to see its record.' : 'Pick a number to see its record.')
      );
      showRecords(requested, write);
      if (guess != null) result.focus({preventScroll:true});
    } else {
      byId('picks').replaceChildren(...round.choices.map(n => {
        const button = element('button', String(n));
        button.type = 'button';
        button.addEventListener('click', () => draw(true, n));
        return button;
      }));
      state(write);
    }
  }

  function play() {
    byId('source').open = false;
    draw(false);
    title.focus({preventScroll:true});
    window.scrollTo(0,0);
  }
  next.addEventListener('click', () => {
    round = rounds[(rounds.indexOf(round) + 1) % rounds.length];
    play();
  });
  byId('again').addEventListener('click', play);
  byId('prev').addEventListener('click', () => inspect(active - 1));
  byId('forward').addEventListener('click', () => inspect(active + 1));
  copy.addEventListener('click', async () => {
    const url = new URL(location.pathname, location.origin);
    url.hash = state();
    try {
      await navigator.clipboard.writeText(url.href);
      copy.textContent = 'Copied!';
    } catch {
      copy.textContent = 'Copy the address above';
    }
  });
  draw(initial.reveal, null, initial.record, false);
}
