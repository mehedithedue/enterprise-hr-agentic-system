import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // The browser sees one address, so the session cookie works without CORS rules.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
