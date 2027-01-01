/** Dates in the student's own time zone. A "day" is text such as "2027-03-10". */
const pad = (n) => String(n).padStart(2, "0");

function parts(moment, zone) {
  const format = new Intl.DateTimeFormat("en-US", { timeZone: zone, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  return Object.fromEntries(format.formatToParts(new Date(moment)).map((p) => [p.type, p.value]));
}

export function dayOf(moment, zone) {
  const p = parts(moment, zone);
  return `${p.year}-${p.month}-${p.day}`;
}

export function timeOf(moment, zone) {
  const p = parts(moment, zone);
  return `${p.hour}:${p.minute}`;
}

/** Work with days at noon UTC, where no time zone change can move them to another date. */
const asDate = (day) => new Date(`${day}T12:00:00Z`);
const asDay = (date) => `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())}`;

export function addDays(day, count) {
  const date = asDate(day);
  date.setUTCDate(date.getUTCDate() + count);
  return asDay(date);
}

export function addMonths(day, count) {
  const date = asDate(`${day.slice(0, 7)}-01`);
  date.setUTCMonth(date.getUTCMonth() + count);
  return asDay(date);
}

/** The Monday on or before a day. */
export const weekStart = (day) => addDays(day, -((asDate(day).getUTCDay() + 6) % 7));
export const daysFrom = (day, count) => Array.from({ length: count }, (_, i) => addDays(day, i));

/** The moment when clocks in `zone` show this day and time, as an ISO text in UTC. */
export function toMoment(day, time, zone) {
  const wanted = Date.parse(`${day}T${time}:00Z`);
  const shown = (moment) => {
    const p = parts(moment, zone);
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
  };
  let moment = wanted;
  // Twice, because the first correction can cross a daylight saving change.
  for (let i = 0; i < 2; i++) moment += wanted - shown(moment);
  return new Date(moment).toISOString();
}

export const formatDay = (day, options = { day: "numeric", month: "short", year: "numeric" }) => asDate(day).toLocaleDateString(undefined, { ...options, timeZone: "UTC" });
export const formatMoment = (moment, zone, options = { dateStyle: "medium", timeStyle: "short" }) => new Date(moment).toLocaleString(undefined, { ...options, timeZone: zone });

/** "45 min" or "2 h 5 min". */
export function formatMinutes(minutes) {
  if (minutes < 60) return `${minutes} min`;
  const rest = minutes % 60;
  return `${Math.floor(minutes / 60)} h${rest ? ` ${rest} min` : ""}`;
}

export function formatSeconds(seconds) {
  if (seconds === null || seconds === undefined) return "Not recorded";
  return seconds < 60 ? `${seconds} s` : `${formatMinutes(Math.floor(seconds / 60))}${seconds % 60 && seconds < 3600 ? ` ${seconds % 60} s` : ""}`;
}

export const browserZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
