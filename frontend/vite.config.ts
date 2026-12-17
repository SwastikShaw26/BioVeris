import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// The BioVeris API only allows CORS from localhost/127.0.0.1 on ports 3000
// and 5173 (see backend/api.py), so the dev and preview servers must stay on
// 5173. strictPort makes Vite fail loudly instead of drifting to another port.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, strictPort: true },
  preview: { port: 5173, strictPort: true },
});
