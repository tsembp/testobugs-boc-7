import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

// The whole view is one self-contained HTML file: the host renders it in a sandboxed frame with no network.
export default defineConfig({
  plugins: [react(), tailwindcss(), viteSingleFile()],
  build: {
    outDir: "../mcp_server/ui",
    emptyOutDir: false,
    rollupOptions: { input: "entoli-app.html" },
  },
});
