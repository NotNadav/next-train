import {
  nextDepartures, describeDeparture, defaultDirection, freshness, isNewer,
} from './logic.js';

const SCHEDULE_URLS = [
  'https://raw.githubusercontent.com/NotNadav/next-train/refs/heads/data/schedule.json',
  './schedule.json',
];
const LS_SCHEDULE = 'nt.schedule';
const LS_DIR = 'nt.direction';
const LS_BOARD = 'nt.board.';
const TICK_MS = 10_000;
const REFETCH_MS = 10 * 60_000;
const NAMES = { arlozorov: 'ארלוזורוב', benGurion: 'בן גוריון' };
const DEFAULT_BOARD = { toPetahTikva: 'arlozorov', toBatYam: 'benGurion' };

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
};

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
};

let schedule = null;
try { schedule = JSON.parse(store.get(LS_SCHEDULE)); } catch {}
let direction = store.get(LS_DIR) || defaultDirection(new Date());
let lastFetch = 0;
let fetchFailed = false;

function boardFor(dir) {
  const saved = store.get(LS_BOARD + dir);
  const stations = schedule?.lightRail?.[dir]?.stations;
  if (saved && (!stations || stations[saved])) return saved;
  return schedule?.lightRail?.[dir]?.defaultBoard || DEFAULT_BOARD[dir];
}

function unitWord(d) {
  if (d.kind === 'hours') return 'שעות';
  return d.num === '1' ? 'דקה' : 'דקות';
}

function renderHero(dep, now, boardName) {
  const main = $('hero-main');
  const time = $('hero-time');
  main.replaceChildren();
  time.replaceChildren();
  $('hero-label').textContent = `הרכבת הבאה מ${boardName}`;
  if (!dep) {
    const msg = schedule ? 'אין יציאות בלו״ז' : fetchFailed ? 'צריך חיבור לאינטרנט פעם אחת כדי להוריד את הלו״ז' : 'טוען לו״ז…';
    main.append(el('div', 'empty', msg));
    return;
  }
  const d = describeDeparture(dep, now);
  if (d.kind === 'now') {
    main.append(el('div', 'big word now', 'עכשיו'));
    time.append('יוצאת ', el('b', null, d.time));
  } else if (d.kind === 'day') {
    main.append(el('div', 'big word', d.day));
    time.append('יוצאת ב־', el('b', null, d.time));
  } else {
    main.append(el('div', `big${d.kind === 'hours' ? ' hours' : ''}`, d.num), el('div', 'unit', unitWord(d)));
    time.append('יוצאת ב־', el('b', null, d.time));
  }
  $('hero').setAttribute('aria-label', d.kind === 'day' ? d.text : `${d.text}, ${d.time}`);
}

function renderRow(li, dep, now) {
  li.replaceChildren();
  if (!dep) return;
  const d = describeDeparture(dep, now);
  const left = el('div');
  if (d.kind === 'day') left.append(el('span', 'row-day', d.day));
  left.append(el('span', 'row-time', d.time));
  const cd = el('div', 'row-cd');
  if (d.kind === 'now') cd.append(el('b', null, 'עכשיו'));
  else if (d.kind === 'day') cd.append('הבאה');
  else cd.append('בעוד ', el('b', null, d.num), d.kind === 'hours' ? ' שע׳' : ' דק׳');
  li.append(left, cd);
}

function render() {
  const now = new Date();
  $('seg').dataset.dir = direction;
  $('route').dataset.dir = direction;
  for (const b of document.querySelectorAll('.seg-btn')) {
    b.setAttribute('aria-selected', String(b.dataset.dir === direction));
  }
  const board = boardFor(direction);
  for (const s of document.querySelectorAll('.stop')) {
    s.classList.toggle('on', s.dataset.st === board);
  }
  const station = schedule?.lightRail?.[direction]?.stations?.[board];
  const deps = nextDepartures(station?.byDate, now, 3);
  renderHero(deps[0], now, station?.name || NAMES[board]);
  renderRow($('r1'), deps[1], now);
  renderRow($('r2'), deps[2], now);

  const f = freshness(schedule?.generatedAt, now);
  const fresh = $('fresh');
  fresh.textContent = schedule ? f.text : '';
  fresh.className = schedule && f.stale ? 'stale' : '';
  $('net').hidden = navigator.onLine;
}

function accept(data) {
  if (!data?.lightRail || !isNewer(data, schedule)) return false;
  schedule = data;
  store.set(LS_SCHEDULE, JSON.stringify(data));
  render();
  return true;
}

async function refresh(force = false) {
  if (!force && Date.now() - lastFetch < REFETCH_MS) return;
  lastFetch = Date.now();
  const results = await Promise.allSettled(SCHEDULE_URLS.map(async (url) => {
    const res = await fetch(url, { cache: 'no-cache' });
    if (!res.ok) throw new Error(res.status);
    accept(await res.json());
  }));
  fetchFailed = results.every((r) => r.status === 'rejected');
  if (fetchFailed && !schedule) render();
}

document.getElementById('seg').addEventListener('click', (e) => {
  const b = e.target.closest('.seg-btn');
  if (!b) return;
  direction = b.dataset.dir;
  store.set(LS_DIR, direction);
  render();
});

document.getElementById('route').addEventListener('click', (e) => {
  const s = e.target.closest('.stop');
  if (!s) return;
  store.set(LS_BOARD + direction, s.dataset.st);
  render();
});

let swReg = null;
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState !== 'visible') return;
  render();
  refresh();
  swReg?.update().catch(() => {});
});
window.addEventListener('pageshow', render);
window.addEventListener('online', () => { render(); refresh(true); });
window.addEventListener('offline', render);
setInterval(() => { if (document.visibilityState === 'visible') render(); }, TICK_MS);

if ('serviceWorker' in navigator) {
  const hadController = !!navigator.serviceWorker.controller;
  let reloaded = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (hadController && !reloaded) {
      reloaded = true;
      location.reload();
    }
  });
  navigator.serviceWorker.addEventListener('message', (e) => {
    if (e.data?.type === 'schedule-updated') accept(e.data.schedule);
  });
  navigator.serviceWorker.register('./sw.js').then((r) => { swReg = r; }).catch(() => {});
}

render();
refresh(true);
