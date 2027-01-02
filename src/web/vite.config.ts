import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  build: { assetsInlineLimit: 0 }, // fonts stay files, so the content security policy can allow only this site
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
