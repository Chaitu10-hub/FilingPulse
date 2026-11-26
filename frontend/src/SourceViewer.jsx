// PHASE 16 / Sprint 5: click a citation -> open the filing section with the quote highlighted.
import { useEffect, useRef, useState } from "react";

export default function SourceViewer({ chunkId, quote, onClose }) {
  const [src, setSrc] = useState(null);
  const [error, setError] = useState("");
  const markRef = useRef(null);

  useEffect(() => {
    setSrc(null);
    setError("");
    const url = "/source/" + encodeURIComponent(chunkId) + "?quote=" + encodeURIComponent(quote || "");
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Source not found (" + r.status + ")"))))
      .then(setSrc)
      .catch((e) => setError(e.message));
  }, [chunkId, quote]);

  useEffect(() => {
    if (markRef.current) markRef.current.scrollIntoView({ block: "center" });
  }, [src]);

  if (error) return <p style={{ color: "crimson" }}>{error} <button onClick={onClose}>Close</button></p>;
  if (!src) return <p>Loading...</p>;

  const { text, start, end, meta } = src;
  return (
    <div style={{ border: "1px solid #ccc", padding: 12, maxHeight: 400, overflow: "auto", marginTop: 12 }}>
      <h3>{meta.company} {meta.form} {meta.filed}, Item {meta.section}</h3>
      <button onClick={onClose}>Close</button>
      <pre style={{ whiteSpace: "pre-wrap" }}>
        {text.slice(0, start)}
        <mark ref={markRef}>{text.slice(start, end)}</mark>
        {text.slice(end)}
      </pre>
    </div>
  );
}
