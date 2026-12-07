import react from "@vitejs/plugin-react";
import vue from "@vitejs/plugin-vue";
import { defineConfig, loadEnv } from "vite";
import type { Plugin } from "vite";

function workbenchSpaFallback(): Plugin {
  const rewrite = (url: string | undefined) => {
    if (!url) return url;
    const [pathname, query = ""] = url.split("?", 2);
    if (
      pathname.startsWith("/workbench/") &&
      pathname !== "/workbench/" &&
      !pathname.split("/").at(-1)?.includes(".")
    ) {
      return `/workbench/index.html${query ? `?${query}` : ""}`;
    }
    return url;
  };

  return {
    name: "workbench-spa-fallback",
    configureServer(server) {
      server.middlewares.use((request, _response, next) => {
        const mutableRequest = request as unknown as { url?: string };
        mutableRequest.url = rewrite(mutableRequest.url);
        next();
      });
    },
    configurePreviewServer(server) {
      server.middlewares.use((request, _response, next) => {
        const mutableRequest = request as unknown as { url?: string };
        mutableRequest.url = rewrite(mutableRequest.url);
        next();
      });
    },
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");

  return {
    plugins: [vue(), react(), workbenchSpaFallback()],
    server: {
      port: 3000,
      strictPort: true,
      allowedHosts: [".trycloudflare.com"],
      proxy: {
        "/api": {
          target: env.VITE_API_PROXY || "http://127.0.0.1:8000",
          changeOrigin: true,
        },
      },
    },
    build: {
      rollupOptions: {
        input: {
          promo: "promo/index.html",
          recruit: "recruit/index.html",
          ops: "ops/index.html",
          workbench: "workbench/index.html",
          privacy: "privacy/index.html",
        },
      },
    },
  };
});
