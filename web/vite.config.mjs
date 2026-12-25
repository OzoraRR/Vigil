import { defineConfig } from "vite";
export default defineConfig({
  build: { rolldownOptions: { input: ["index.html", "legacy.html"] } },
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
