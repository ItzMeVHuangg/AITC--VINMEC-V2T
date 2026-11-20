import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Live-writing visit view (ADR 08, ADR 09). Dev: Vite on :5173 proxies the API to FastAPI on :8090, so the browser
// stays same-origin (no CORS). Prod: `npm run build` → dist/, served by FastAPI at "/". Fonts are bundled
// (@fontsource), no CDN at runtime.
const env = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env ?? {};
const API = env.V2T_API ?? "http://127.0.0.1:8090";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: "127.0.0.1",
    proxy: { "/v2t": API, "/health": API },
  },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
