import { createClient } from "@supabase/supabase-js";

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;

if (!url || !key) {
  // Shown in the browser console during local development without a .env.local file.
  console.error("Missing VITE_SUPABASE_URL or VITE_SUPABASE_PUBLISHABLE_KEY. See web/.env.example.");
}

export const supabase = createClient(url ?? "http://localhost", key ?? "missing", {
  auth: {
    flowType: "pkce",
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: true,
  },
});

/** Where Google/GitHub send the user back after sign-in. */
export function redirectUrl(): string {
  return new URL(import.meta.env.BASE_URL, window.location.origin).toString();
}
