import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",

      // ✅ Auto-inject SW registration into the built HTML (no virtual:pwa-register, no manual register)
      injectRegister: "script",

      // ✅ Ensure a real sw.js is generated at build time
      strategies: "generateSW",
      filename: "sw.js",

      includeAssets: [
        "favicon.ico",
        "apple-touch-icon.png",
        "icons/icon-192.png",
        "icons/icon-512.png",
        "icons/maskable-512.png",
      ],

      manifest: {
        name: "Audiobook App",
        short_name: "Audiobook",
        description: "Convert PDFs to an audiobook with synced transcript.",
        start_url: "/",
        scope: "/",
        display: "standalone",
        background_color: "#0b0b0f",
        theme_color: "#ff5bbd",
        icons: [
          {
            src: "icons/icon-192.png",
            sizes: "192x192",
            type: "image/png",
          },
          {
            src: "icons/icon-512.png",
            sizes: "512x512",
            type: "image/png",
          },
          {
            src: "icons/maskable-512.png",
            sizes: "512x512",
            type: "image/png",
            purpose: "maskable",
          },
        ],
      },

      workbox: {
        runtimeCaching: [
          {
            urlPattern: ({ url }) =>
              url.pathname.startsWith("/api/audio/") ||
              url.pathname.startsWith("/api/vtt/"),
            handler: "NetworkOnly",
          },
        ],
      },
    }),
  ],
});
