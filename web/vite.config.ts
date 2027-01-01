/// <reference types="vitest/config" />
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";
import { defineConfig, loadEnv, type Plugin } from "vite";

const PAYPAL_URL_RE = /^https:\/\/(www\.)?(paypal\.me|paypal\.com)\/[A-Za-z0-9/_\-.?=&%]+$/;

/** Donation button is shown only when switched on AND the PayPal link looks valid. */
function donateUrl(enabled: string | undefined, url: string | undefined): string | null {
  if ((enabled ?? "").trim().toLowerCase() !== "true") return null;
  const value = (url ?? "").trim();
  if (!PAYPAL_URL_RE.test(value)) {
    console.warn(`[donate] DONATE_ENABLED is true but PAYPAL_URL is not a valid PayPal link, so the button stays hidden.`);
    return null;
  }
  return value;
}

/** Adds a strict Content-Security-Policy to production HTML (GitHub Pages cannot send headers). */
function contentSecurityPolicy(supabaseUrl: string): Plugin {
  const origin = supabaseUrl ? new URL(supabaseUrl).origin : "";
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data: https://*.googleusercontent.com https://avatars.githubusercontent.com",
    "font-src 'self'",
    `connect-src 'self' ${origin}`.trim(),
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
    "upgrade-insecure-requests",
  ].join("; ");
  return {
    name: "content-security-policy",
    apply: "build",
    transformIndexHtml(html) {
      return html.replace(
        /<meta charset="UTF-8" \/>/,
        (charset) => `${charset}\n    <meta http-equiv="Content-Security-Policy" content="${policy}" />`,
      );
    },
  };
}

export default defineConfig(({ mode, command }) => {
  const env = { ...loadEnv(mode, process.cwd(), ""), ...process.env };
  const supabaseUrl = (env.VITE_SUPABASE_URL ?? "").replace(/\/+$/, "");
  if (command === "build" && mode === "production" && (!supabaseUrl || !env.VITE_SUPABASE_PUBLISHABLE_KEY)) {
    throw new Error("VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY must be set for a production build");
  }
  return {
    base: "/job-alert-bot/",
    plugins: [react(), tailwindcss(), contentSecurityPolicy(supabaseUrl)],
    define: {
      __DONATE_URL__: JSON.stringify(donateUrl(env.VITE_DONATE_ENABLED, env.VITE_PAYPAL_URL)),
    },
    build: {
      target: "es2022",
      sourcemap: false,
      rollupOptions: {
        input: {
          main: resolve(import.meta.dirname, "index.html"),
          privacy: resolve(import.meta.dirname, "privacy/index.html"),
          terms: resolve(import.meta.dirname, "terms/index.html"),
        },
      },
    },
    test: {
      environment: "jsdom",
      include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    },
  };
});
