export const TZ = 'Asia/Jerusalem';
const DAY = 86400;
const WEEKDAYS = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת'];
const WD_INDEX = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

const fmt = new Intl.DateTimeFormat('en-US', {
  timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23', weekday: 'short',
});

export function israelParts(date) {
  const p = {};
  for (const { type, value } of fmt.formatToParts(date)) p[type] = value;
  return {
    date: `${p.year}-${p.month}-${p.day}`,
    hour: +p.hour,
    minute: +p.minute,
    second: +p.second,
    weekday: WD_INDEX[p.weekday],
  };
}

export function dayNumber(isoDate) {
  const [y, m, d] = isoDate.split('-').map(Number);
  return Date.UTC(y, m - 1, d) / 86400000;
}

export function isoFromDayNumber(n) {
  return new Date(n * 86400000).toISOString().slice(0, 10);
}

export function weekdayOf(isoDate) {
  return new Date(dayNumber(isoDate) * 86400000).getUTCDay();
}

export function nowSeconds(date) {
  const p = israelParts(date);
  return dayNumber(p.date) * DAY + p.hour * 3600 + p.minute * 60 + p.second;
}

function hhmmToSec(t) {
  const [h, m] = t.split(':').map(Number);
  return h * 3600 + m * 60;
}

export function nextDepartures(byDate, now, n = 3) {
  if (!byDate) return [];
  const nowS = nowSeconds(now);
  const today = dayNumber(israelParts(now).date);
  const out = [];
  for (const date of Object.keys(byDate).sort()) {
    const dn = dayNumber(date);
    if (dn < today - 1) continue;
    for (const item of byDate[date]) {
      const at = dn * DAY + hhmmToSec(item);
      if (at < nowS) continue;
      out.push({ date, time: item, at, secondsLeft: at - nowS });
    }
    if (out.length >= n && dn > today) break;
  }
  out.sort((a, b) => a.at - b.at);
  return out.slice(0, n).map((d) => ({ ...d, minutesLeft: Math.ceil(d.secondsLeft / 60) }));
}

export function dayLabel(isoDate, time, now) {
  const today = dayNumber(israelParts(now).date);
  const dn = dayNumber(isoDate);
  if (dn === today) return '';
  const wd = weekdayOf(isoDate);
  if (wd === 6 && time >= '16:00') return 'מוצ״ש';
  if (dn === today + 1) return 'מחר';
  return `יום ${WEEKDAYS[wd]}`;
}

export function describeDeparture(dep, now) {
  const s = dep.secondsLeft;
  const sameDay = dep.date === israelParts(now).date;
  if (s < 60) return { kind: 'now', text: 'עכשיו', time: dep.time };
  const m = Math.ceil(s / 60);
  if (m < 60) return { kind: 'mins', num: String(m), unit: 'דק׳', text: `בעוד ${m} דק׳`, time: dep.time };
  if (sameDay || m < 180) {
    const h = Math.floor(m / 60);
    const mm = m % 60;
    const num = `${h}:${String(mm).padStart(2, '0')}`;
    return { kind: 'hours', num, unit: 'שע׳', text: `בעוד ${num} שע׳`, time: dep.time };
  }
  const label = dayLabel(dep.date, dep.time, now);
  return { kind: 'day', day: label, text: `הבאה: ${label} ${dep.time}`, time: dep.time };
}

export function defaultDirection(now) {
  return israelParts(now).hour < 13 ? 'toPetahTikva' : 'toBatYam';
}

export function freshness(generatedAt, now) {
  if (!generatedAt) return { text: 'אין לו״ז', stale: true };
  const gen = new Date(generatedAt);
  const p = israelParts(gen);
  const [, mo, d] = p.date.split('-');
  const text = `לו״ז עודכן: ${+d}.${+mo} ${String(p.hour).padStart(2, '0')}:${String(p.minute).padStart(2, '0')}`;
  const stale = (now - gen) / 86400000 > 3;
  return { text, stale };
}

export function isNewer(candidate, current) {
  if (!candidate || !candidate.generatedAt) return false;
  if (!current || !current.generatedAt) return true;
  return new Date(candidate.generatedAt) > new Date(current.generatedAt);
}
