import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// During `npm run dev`, the frontend runs on its own port (5173) and
// proxies API calls to the FastAPI backend on 8000, so the app code
// can always call relative paths like `/lessons` without CORS issues,
// whether it's running via `vite dev` or served by FastAPI itself
// after `npm run build`.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/auth": "http://127.0.0.1:8000",
      "/predict": "http://127.0.0.1:8000",
      "/lessons": "http://127.0.0.1:8000",
      "/courses": "http://127.0.0.1:8000",
      "/modules": "http://127.0.0.1:8000",
      "/practice": "http://127.0.0.1:8000",
      "/preprocess": "http://127.0.0.1:8000",
      "/progress": "http://127.0.0.1:8000",
      "/profile": "http://127.0.0.1:8000",
      "/analytics": "http://127.0.0.1:8000",
      "/recommendations": "http://127.0.0.1:8000",
      "/staff": "http://127.0.0.1:8000",
      "/admin": "http://127.0.0.1:8000",
      "/assessments": "http://127.0.0.1:8000",
      "/certificates": "http://127.0.0.1:8000",
      "/reports": "http://127.0.0.1:8000",
      "/report-files": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: "dist",
  },
});
