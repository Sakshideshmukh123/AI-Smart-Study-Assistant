import { Bar, BarChart, CartesianGrid, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { addDays, formatDay, formatMinutes, weekStart } from "../lib/dates";

const AXIS = { tickLine: false, axisLine: { stroke: "var(--line)" }, tick: { fill: "var(--muted)", fontSize: 13 } };
const TIP = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 },
  labelStyle: { color: "var(--ink)", fontWeight: 600 },
  itemStyle: { color: "var(--muted)" },
};
const Chart = ({ label, height = 240, children }) => <div role="img" aria-label={label} style={{ height }}><ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer></div>;

/** `data`: [{ label, minutes }] */
export function StudyTimeChart({ data, height }) {
  return (
    <Chart height={height} label={data.map((d) => `${d.label}: ${formatMinutes(d.minutes)}`).join(", ")}>
      <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -8 }} accessibilityLayer={false}>
        <CartesianGrid vertical={false} stroke="var(--line)" />
        <XAxis dataKey="label" minTickGap={12} {...AXIS} />
        <YAxis allowDecimals={false} tickFormatter={(v) => `${v} m`} {...AXIS} />
        <Tooltip cursor={{ fill: "var(--sunken)" }} formatter={(v) => [formatMinutes(v), "Study time"]} {...TIP} />
        <Bar dataKey="minutes" fill="var(--chart)" maxBarSize={28} radius={[4, 4, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </Chart>
  );
}

/** `data`: [{ number, percent, title, detail }] */
export function ScoreChart({ data }) {
  return (
    <Chart label={data.map((d) => `Result ${d.number}, ${d.title}: ${d.percent}%`).join(", ")}>
      <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -12 }} accessibilityLayer={false}>
        <CartesianGrid vertical={false} stroke="var(--line)" />
        <XAxis dataKey="number" minTickGap={16} {...AXIS} />
        <YAxis domain={[0, 100]} ticks={[0, 50, 100]} tickFormatter={(v) => `${v}%`} {...AXIS} />
        <Tooltip labelFormatter={(n, [point] = []) => point?.payload.title ?? n} formatter={(v, _, { payload }) => [`${v}%, ${payload.detail}`, "Score"]} {...TIP} />
        <Line dataKey="percent" stroke="var(--chart)" strokeWidth={2} dot={{ r: 4, fill: "var(--chart)", stroke: "var(--surface)", strokeWidth: 2 }} activeDot={{ r: 6 }} isAnimationActive={false} />
      </LineChart>
    </Chart>
  );
}

/** Horizontal bars for names and percentages. `data`: [{ name, percent, detail }] */
export function PercentBars({ data }) {
  const shorten = (name) => (name.length > 18 ? `${name.slice(0, 17)}…` : name);
  return (
    <Chart height={data.length * 40 + 8} label={data.map((d) => `${d.name}: ${d.percent}%`).join(", ")}>
      <BarChart data={data} layout="vertical" margin={{ top: 0, right: 48, bottom: 0, left: 0 }} accessibilityLayer={false}>
        <XAxis type="number" hide domain={[0, 100]} />
        <YAxis type="category" dataKey="name" width={130} tickFormatter={shorten} {...AXIS} />
        <Tooltip cursor={{ fill: "var(--sunken)" }} formatter={(v, _, { payload }) => [`${v}% (${payload.detail})`, "Right answers"]} {...TIP} />
        <Bar dataKey="percent" fill="var(--chart)" barSize={16} radius={[0, 4, 4, 0]} isAnimationActive={false}>
          <LabelList dataKey="percent" position="right" formatter={(v) => `${v}%`} fill="var(--ink)" fontSize={13} />
        </Bar>
      </BarChart>
    </Chart>
  );
}

/** One hue from light to dark. Step 0 means no activity. */
const STEPS = [0, 25, 45, 70, 100];
const shade = (step) => (step ? `color-mix(in oklab, var(--chart) ${STEPS[step]}%, var(--surface))` : "var(--sunken)");
const stepOf = ({ minutes, assessments }) => (minutes >= 90 ? 4 : minutes >= 45 ? 3 : minutes >= 15 ? 2 : minutes || assessments ? 1 : 0);

/** A square for each day of the last 26 weeks. `days` holds only days with activity. */
export function ActivityCalendar({ days, today }) {
  const saved = new Map(days.map((d) => [d.date, d]));
  const first = weekStart(addDays(today, -25 * 7));
  const weeks = Array.from({ length: 26 }, (_, w) => Array.from({ length: 7 }, (_, d) => addDays(first, w * 7 + d)));
  const describe = (day) => {
    const { minutes = 0, assessments = 0 } = saved.get(day) ?? {};
    return `${formatDay(day)}: ${formatMinutes(minutes)}, ${assessments} ${assessments === 1 ? "assessment" : "assessments"}`;
  };
  return (
    <div>
      <div role="img" aria-label={`Study calendar. ${days.length} active days in the last 26 weeks.`} className="flex gap-[3px] overflow-x-auto pb-2">
        {weeks.map((week, i) => {
          const month = week[0].slice(0, 7) !== weeks[i - 1]?.[0].slice(0, 7) && i < 25;
          return (
            <div key={week[0]} className="min-w-3 flex-1 space-y-[3px]">
              <p className="h-5 overflow-visible text-xs whitespace-nowrap text-muted">{month && <span className="inline-block w-0">{formatDay(week[0], { month: "short" })}</span>}</p>
              {week.map((day) => (day > today ? <div key={day} className="aspect-square" /> : <div key={day} title={describe(day)} className="aspect-square rounded-[3px]" style={{ background: shade(stepOf(saved.get(day) ?? {})) }} />))}
            </div>
          );
        })}
      </div>
      <p className="mt-2 flex flex-wrap items-center gap-1.5 text-sm text-muted">Less{STEPS.map((_, i) => <span key={i} aria-hidden className="size-3 rounded-[3px]" style={{ background: shade(i) }} />)}More. The strongest colour is 90 minutes or longer.</p>
    </div>
  );
}

/** Tiles for topics. The number and the level are always written, so colour is never the only sign. */
export function TopicHeatmap({ rows }) {
  return (
    <div className="space-y-4">
      {rows.map(({ name, topics }) => (
        <div key={name}>
          <h3 className="mb-2 text-sm text-muted">{name}</h3>
          <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-4">
            {topics.map((t, i) => {
              const strength = t.percent === null ? 0 : 8 + t.percent * 0.32; // Stays pale enough for dark text.
              return (
                <li key={i} title={`${t.title}: ${t.correct} of ${t.answered} right`} className="rounded-lg border border-line p-3 text-sm" style={{ background: `color-mix(in oklab, var(--chart) ${strength}%, var(--surface))` }}>
                  <p className="truncate font-medium">{t.title}</p>
                  <p>{t.percent === null ? "Too few answers" : `${t.percent}%`}</p>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </div>
  );
}
