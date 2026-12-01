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

function boardFor(dir) {
  const d = schedule?.lightRail?.[dir];
  const saved = store.get(LS_BOARD + dir);
  if (d && saved && d.stations?.[saved]) return saved;
  return d?.defaultBoard;
}

function renderCountdown(card, dep, now, hero) {
  card.replaceChildren();
  if (!dep) {
    if (hero) card.append(el('div', 'empty', schedule ? 'אין יציאות בלו״ז' : 'טוען לו״ז…'));
    return;
  }
  const d = describeDeparture(dep, now);
  const cd = el('div', 'cd');
  if (d.kind === 'now') {
    cd.append(el('span', 'cd-now', d.text));
  } else if (d.kind === 'day') {
    card.append(el('div', 'next-label', 'הבאה'));
    cd.append(el('span', 'cd-day', d.day));
  } else {
    cd.append(el('span', 'cd-pre', 'בעוד'), el('span', 'cd-num', d.num), el('span', 'cd-unit', d.unit));
  }
  card.append(cd, el('div', 'clock', d.time));
  card.setAttribute('aria-label', d.kind === 'day' ? d.text : `${d.text}, ${d.time}`);
}

function render() {
  const now = new Date();
  for (const b of document.querySelectorAll('.seg-btn')) {
    b.setAttribute('aria-selected', String(b.dataset.dir === direction));
  }
  const dirData = schedule?.lightRail?.[direction];
  const board = boardFor(direction);
  const station = dirData?.stations?.[board];
  $('board-name').textContent = station?.name || (direction === 'toPetahTikva' ? 'ארלוזורוב' : 'בן גוריון');

  const deps = nextDepartures(station?.byDate, now, 3);
  renderCountdown($('c0'), deps[0], now, true);
  renderCountdown($('c1'), deps[1], now, false);
  renderCountdown($('c2'), deps[2], now, false);

  const f = freshness(schedule?.generatedAt, now);
  const fresh = $('fresh');
  fresh.textContent = f.text;
  fresh.className = f.stale ? 'stale' : '';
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
  await Promise.allSettled(SCHEDULE_URLS.map(async (url) => {
    const res = await fetch(url, { cache: 'no-cache' });
    if (res.ok) accept(await res.json());
  }));
}

function setDirection(dir) {
  direction = dir;
  store.set(LS_DIR, dir);
  render();
}

document.querySelector('.seg').addEventListener('click', (e) => {
  const b = e.target.closest('.seg-btn');
  if (b) setDirection(b.dataset.dir);
});

$('board').addEventListener('click', () => {
  const stations = Object.keys(schedule?.lightRail?.[direction]?.stations || {});
  if (stations.length < 2) return;
  const cur = boardFor(direction);
  const next = stations[(stations.indexOf(cur) + 1) % stations.length];
  store.set(LS_BOARD + direction, next);
  render();
});

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    render();
    refresh();
  }
});
window.addEventListener('pageshow', render);
window.addEventListener('online', () => { render(); refresh(true); });
window.addEventListener('offline', render);
setInterval(() => { if (document.visibilityState === 'visible') render(); }, TICK_MS);

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('./sw.js').catch(() => {});
  navigator.serviceWorker.addEventListener('message', (e) => {
    if (e.data?.type === 'schedule-updated') accept(e.data.schedule);
  });
}

render();
refresh(true);
