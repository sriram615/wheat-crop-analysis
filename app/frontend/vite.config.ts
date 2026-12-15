import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Dev: `npm run dev` proxies /api to the FastAPI server on :8000.
// Build: `npm run build` writes the static app to ../web_dist, which FastAPI serves.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: { outDir: "../web_dist", emptyOutDir: true, chunkSizeWarningLimit: 900 },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
