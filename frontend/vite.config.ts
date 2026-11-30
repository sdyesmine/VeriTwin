import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Le build est servi par Flask sous /static/app/ (python app.py suffit, sans npm).
// En développement (npm run dev), les appels /api sont redirigés vers Flask sur le port 5000.
export default defineConfig({
  base: "/static/app/",
  plugins: [react(), tailwindcss()],
  build: { outDir: "../static/app", emptyOutDir: true, chunkSizeWarningLimit: 900 },
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:5000", "/static/logo.svg": "http://127.0.0.1:5000" } },
});
