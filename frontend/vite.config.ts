import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The built files go into src/methods_root_finder/web/static, which FastAPI serves.
// That build is committed, so `uv run main.py` works without Node.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "../src/methods_root_finder/web/static",
    emptyOutDir: true,
  },
  server: {
    // `npm run dev` forwards API calls to the Python server on port 8000
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
