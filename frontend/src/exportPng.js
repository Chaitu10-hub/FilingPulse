// PHASE 16 / Sprint 6: download a chart as a PNG image (made in the browser).
import { toPng } from "html-to-image";

export async function downloadPng(node) {
  const url = await toPng(node, { backgroundColor: "#ffffff" });
  const a = document.createElement("a");
  a.href = url;
  a.download = "chart.png";
  a.click();
}
