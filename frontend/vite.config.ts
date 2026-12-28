import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath, URL } from "node:url";

const proxy = {
  "/api": {
    target: process.env.VITE_API_PROXY_TARGET || "http://127.0.0.1:5000",
    changeOrigin: true,
    xfwd: true,
    rewrite: (path: string) => path.replace(/^\/api/, ""),
  },
  "/mediedu-svc": {
    target: "http://127.0.0.1:5088",
    rewrite: (path: string) => path.replace(/^\/mediedu-svc/, "") || "/",
  },
};

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    host: "127.0.0.1",
    port: 3010,
    strictPort: false,
    proxy,
  },
  preview: {
    host: "0.0.0.0",
    port: 3010,
    strictPort: true,
    proxy,
  },
});
