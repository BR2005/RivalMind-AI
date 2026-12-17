import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("/node_modules/")) {
            if (
              /recharts|d3-|victory-vendor|react-smooth|redux|immer|reselect/.test(
                id,
              )
            )
              return "charts";
            if (/motion|radix-ui|lucide/.test(id)) return "interface";
            return "vendor";
          }
        },
      },
    },
  },
  server: {
    proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } },
  },
});
