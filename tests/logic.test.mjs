import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import {
  nextDepartures, describeDeparture, defaultDirection, freshness, israelParts, isNewer, dayLabel,
} from '../site/logic.js';

const at = (iso) => new Date(iso);

test('israelParts uses Asia/Jerusalem regardless of the process timezone', () => {
  const p = israelParts(at('2026-12-02T21:58:00Z'));
  assert.equal(p.date, '2026-12-02');
  assert.equal(p.hour, 23);
  assert.equal(p.minute, 58);
  const summer = israelParts(at('2026-07-01T05:00:00Z'));
  assert.equal(summer.hour, 8);
});

test('23:58 with a 00:05 departure on the next date shows "בעוד 7 דק׳"', () => {
  const byDate = { '2026-12-02': ['23:40'], '2026-12-03': ['00:05', '00:20'] };
  const now = at('2026-12-02T23:58:00+02:00');
  const [first] = nextDepartures(byDate, now);
  assert.equal(first.date, '2026-12-03');
  assert.equal(first.time, '00:05');
  assert.equal(first.minutesLeft, 7);
  assert.equal(describeDeparture(first, now).text, 'בעוד 7 דק׳');
});

test('returns the next 3, nearest first, dropping past departures', () => {
  const byDate = { '2026-12-02': ['08:30', '08:38', '08:41', '08:47', '08:55'] };
  const deps = nextDepartures(byDate, at('2026-12-02T08:39:00+02:00'));
  assert.deepEqual(deps.map((d) => d.time), ['08:41', '08:47', '08:55']);
  assert.equal(deps[0].minutesLeft, 2);
});

test('departure disappears once its minute has passed, "עכשיו" in the last minute', () => {
  const byDate = { '2026-12-02': ['08:41', '08:47'] };
  const d1 = nextDepartures(byDate, at('2026-12-02T08:40:30+02:00'));
  assert.equal(describeDeparture(d1[0], at('2026-12-02T08:40:30+02:00')).text, 'עכשיו');
  const d2 = nextDepartures(byDate, at('2026-12-02T08:41:01+02:00'));
  assert.equal(d2[0].time, '08:47');
});

test('countdown rounds up', () => {
  const byDate = { '2026-12-02': ['08:41'] };
  const now = at('2026-12-02T08:38:59+02:00');
  assert.equal(nextDepartures(byDate, now)[0].minutesLeft, 3);
});

test('Friday afternoon after the last Red Line departure shows the Saturday-night one with its day', () => {
  const byDate = {
    '2026-12-04': ['14:48', '14:57', '15:08'],
    '2026-12-05': ['18:28', '18:38', '18:39'],
    '2026-12-06': ['05:30'],
  };
  const now = at('2026-12-04T16:00:00+02:00');
  const deps = nextDepartures(byDate, now);
  assert.equal(deps.length, 3);
  const d = describeDeparture(deps[0], now);
  assert.equal(d.kind, 'day');
  assert.equal(d.text, 'הבאה: מוצ״ש 18:28');
});

test('Friday afternoon against the real generated schedule (if built)', (t) => {
  const path = new URL('../out/schedule.json', import.meta.url);
  if (!existsSync(path)) return t.skip('out/schedule.json not built');
  const s = JSON.parse(readFileSync(path, 'utf8'));
  const by = s.lightRail.toBatYam.stations.benGurion.byDate;
  const friday = Object.keys(by).find((d) => new Date(`${d}T12:00:00Z`).getUTCDay() === 5);
  if (!friday) return t.skip('no Friday in feed window');
  const last = by[friday].at(-1);
  const [h, m] = last.split(':').map(Number);
  const mins = h * 60 + m + 5;
  const hhmm = `${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}`;
  const now = at(`${friday}T${hhmm}:00+02:00`);
  const [first] = nextDepartures(by, now);
  assert.ok(first, 'there is a next departure');
  assert.equal(new Date(`${first.date}T12:00:00Z`).getUTCDay(), 6);
  assert.equal(describeDeparture(first, now).day, 'מוצ״ש');
});

test('long waits: same day in hours, other days by day label', () => {
  const now = at('2026-12-02T10:00:00+02:00');
  const later = nextDepartures({ '2026-12-02': ['12:15'] }, now)[0];
  assert.equal(describeDeparture(later, now).text, 'בעוד 2:15 שע׳');
  const tomorrow = nextDepartures({ '2026-12-03': ['18:00'] }, now)[0];
  assert.equal(describeDeparture(tomorrow, now).text, 'הבאה: מחר 18:00');
  assert.equal(dayLabel('2026-12-06', '08:00', now), 'יום ראשון');
});

test('default direction: before 13:00 Petah Tikva, from 13:00 Bat Yam (Israel time)', () => {
  assert.equal(defaultDirection(at('2026-12-02T12:59:00+02:00')), 'toPetahTikva');
  assert.equal(defaultDirection(at('2026-12-02T13:00:00+02:00')), 'toBatYam');
});

test('freshness: warning after 3 days', () => {
  const gen = '2026-12-02T03:31:00+02:00';
  const f1 = freshness(gen, at('2026-12-03T09:00:00+02:00'));
  assert.equal(f1.text, 'לו״ז עודכן: 2.12 03:31');
  assert.equal(f1.stale, false);
  assert.equal(freshness(gen, at('2026-12-05T09:00:00+02:00')).stale, true);
});

test('isNewer compares generatedAt', () => {
  assert.equal(isNewer({ generatedAt: '2026-12-02T03:31:00+02:00' }, { generatedAt: '2026-12-01T03:31:00+02:00' }), true);
  assert.equal(isNewer({ generatedAt: '2026-12-01T03:31:00+02:00' }, { generatedAt: '2026-12-01T03:31:00+02:00' }), false);
  assert.equal(isNewer({ generatedAt: '2026-12-01T03:31:00+02:00' }, null), true);
});
