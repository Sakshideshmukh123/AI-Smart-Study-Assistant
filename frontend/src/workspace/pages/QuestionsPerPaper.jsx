import { Bar, BarChart, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

/** How many different questions were found in each paper. Uses only the analysis sent by the API. */
export default function QuestionsPerPaper({ questions }) {
  const counts = new Map();
  for (const { papers } of questions) {
    for (const { id, filename } of papers) counts.set(id, { filename, count: (counts.get(id)?.count ?? 0) + 1 });
  }
  const data = [...counts.values()].sort((a, b) => b.count - a.count);
  // Keep the end of long names, because papers often differ only by their date.
  const shorten = (name) => {
    const title = name.replace(/\.pdf$/i, "");
    return title.length > 20 ? `${title.slice(0, 8)}…${title.slice(-11)}` : title;
  };

  return (
    <figure>
      <figcaption className="mb-3 font-display text-lg font-semibold">Questions found in each paper</figcaption>
      <div role="img" aria-label={data.map((d) => `${d.filename}: ${d.count} questions`).join(", ")} style={{ height: data.length * 40 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 0, right: 36, bottom: 0, left: 0 }} accessibilityLayer={false}>
            <XAxis type="number" hide domain={[0, "dataMax"]} />
            <YAxis type="category" dataKey="filename" width={160} tickFormatter={shorten} axisLine={{ stroke: "var(--line)" }} tickLine={false} tick={{ fill: "var(--muted)", fontSize: 13 }} />
            <Tooltip cursor={{ fill: "var(--sunken)" }} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 }} labelStyle={{ color: "var(--ink)", fontWeight: 600 }} itemStyle={{ color: "var(--muted)" }} />
            <Bar dataKey="count" name="Questions" fill="var(--chart)" barSize={16} radius={[0, 4, 4, 0]} isAnimationActive={false}>
              <LabelList dataKey="count" position="right" fill="var(--ink)" fontSize={13} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
