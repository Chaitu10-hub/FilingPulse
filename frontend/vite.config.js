import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Forward API calls to the FastAPI backend (Phase 15) so the browser sees one address.
const api = "http://127.0.0.1:8000";
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/chat": api, "/source": api, "/chart": api, "/export": api, "/filings": api, "/health": api },
  },
});
