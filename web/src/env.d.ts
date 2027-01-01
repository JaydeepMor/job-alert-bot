/// <reference types="vite/client" />

declare const __DONATE_URL__: string | null;

interface ImportMetaEnv {
  readonly VITE_SUPABASE_URL: string;
  readonly VITE_SUPABASE_PUBLISHABLE_KEY: string;
}
