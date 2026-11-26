// PHASE 16 / Sprint 6: chart with source links, ask-about-this-chart, CSV and PNG export.
import { useRef, useState } from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from "recharts";
import { downloadPng } from "./exportPng.js";

export default function ChartCard({ data, onCite }) {
  const ref = useRef(null);
  const [q, setQ] = useState("");
  const [reply, setReply] = useState(null);

  if (data.series.length === 0) return <p>Not available: {data.missing.join(", ")}</p>;

  const rows = data.series[0].points.map((p, i) => {
    const row = { period: p.period };
    data.series.forEach((s) => { row[s.metric] = s.points[i]?.value; });
    return row;
  });
  const filings = [...new Set(data.series.flatMap((s) => s.points.map((p) => p.filing)))];
  const base = "https://www.sec.gov/Archives/edgar/data/" + data.cik + "/";

  async function exportCsv() {
    const r = await fetch("/export/csv", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    });
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a");
    a.href = url; a.download = "comparison.csv"; a.click();
  }

  async function askChart() {
    const r = await fetch("/chart/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, chart: data }),
    });
    setReply(await r.json());
  }

  return (
    <div style={{ border: "1px solid #ddd", padding: 12, marginTop: 8 }}>
      <div ref={ref} style={{ background: "#fff" }}>
        <h3>{data.title}</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={rows}>
            <XAxis dataKey="period" /><YAxis /><Tooltip /><Legend />
            {data.series.map((s, i) => <Bar key={s.metric} dataKey={s.metric} fill={["#4f46e5", "#16a34a", "#d97706"][i % 3]} />)}
          </BarChart>
        </ResponsiveContainer>
      </div>
      {data.missing.length > 0 && <p>Not available: {data.missing.join(", ")}</p>}
      <p>Sources: {filings.map((f) => (
        <a key={f} href={base + f.replaceAll("-", "") + "/"} target="_blank" rel="noreferrer">{f} </a>
      ))}</p>
      <button onClick={exportCsv}>Download CSV</button>{" "}
      <button onClick={() => downloadPng(ref.current)}>Download PNG</button>
      <div style={{ marginTop: 8 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask about this chart..." style={{ width: "60%" }} />
        <button onClick={askChart} disabled={!q}>Ask</button>
        {reply && (
          <div>
            <p>{reply.answer}</p>
            {reply.citations?.map((c, i) => (
              <button key={i} onClick={() => onCite(c)}>{c.chunk_id}</button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
