// PHASE 16: the chat page. Calls the FastAPI backend (Phase 15).
import { useState } from "react";
import SourceViewer from "./SourceViewer.jsx";
import ChartCard from "./ChartCard.jsx";

export default function App() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]); // {role, kind, data}
  const [loading, setLoading] = useState(false);
  const [cite, setCite] = useState(null); // {chunk_id, quote}

  async function send() {
    const message = input.trim();
    if (!message) return;
    const history = messages.slice(-4).map((m) => m.role + ": " + (m.text || m.data?.answer || "")).join("\n");
    setMessages((m) => [...m, { role: "user", text: message }]);
    setInput("");
    setLoading(true);
    try {
      const r = await fetch("/chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, history }),
      });
      if (!r.ok) throw new Error("Server error " + r.status);
      const out = await r.json();
      setMessages((m) => [...m, { role: "bot", kind: out.type, data: out.data }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "bot", kind: "error", text: e.message }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: 16, fontFamily: "system-ui" }}>
      <h1>FilingPulse</h1>
      {messages.map((m, i) => (
        <div key={i} style={{ margin: "12px 0" }}>
          <b>{m.role === "user" ? "You" : "FilingPulse"}:</b>
          {m.text && <p>{m.text}</p>}
          {m.kind === "answer" && (
            <div>
              <p>{m.data.answer}</p>
              {!m.data.found_in_filings && <em>(Not found in the filings)</em>}
              {m.data.citations.map((c, j) => (
                <button key={j} onClick={() => setCite(c)} title={c.quote}>[{c.chunk_id}]</button>
              ))}
            </div>
          )}
          {m.kind === "chart" && <ChartCard data={m.data} onCite={setCite} />}
        </div>
      ))}
      {loading && <p>Thinking...</p>}
      <div style={{ display: "flex", gap: 8 }}>
        <input style={{ flex: 1 }} value={input} onChange={(e) => setInput(e.target.value)}
               onKeyDown={(e) => e.key === "Enter" && send()} placeholder="Ask about a filing..." />
        <button onClick={send} disabled={loading}>Send</button>
      </div>
      {cite && <SourceViewer chunkId={cite.chunk_id} quote={cite.quote} onClose={() => setCite(null)} />}
    </div>
  );
}
