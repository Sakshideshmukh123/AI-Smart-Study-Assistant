import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // The browser calls /api on the same address, so no CORS setup is needed in development.
    proxy: { "/api": process.env.API_PROXY ?? "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom", setupFiles: "./src/test/setup.js", testTimeout: 15000 },
});
