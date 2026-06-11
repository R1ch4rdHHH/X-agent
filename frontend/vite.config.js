// AI Generated Start
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
    base: "/",
    plugins: [react()],
    build: {
        outDir: "../src/xagent/web/static/react",
        assetsDir: "assets",
        emptyOutDir: true,
    },
    server: {
        proxy: {
            "/api": "http://127.0.0.1:8000",
        },
    },
});
// AI Generated End
