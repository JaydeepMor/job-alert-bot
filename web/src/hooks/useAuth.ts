import type { Session } from "@supabase/supabase-js";
import { useCallback, useEffect, useState } from "react";
import { loadProfile, type Profile } from "../lib/api";
import { redirectUrl, supabase } from "../lib/supabase";

export type Provider = "google" | "github";

export function useAuth() {
  const [session, setSession] = useState<Session | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    supabase.auth.getSession().then(({ data, error: err }) => {
      if (!active) return;
      if (err) setError(err.message);
      setSession(data.session);
      if (!data.session) setLoading(false);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next);
      if (!next) {
        setProfile(null);
        setLoading(false);
      }
    });
    // Google/GitHub can send the user back with an error (e.g. they cancelled).
    const params = new URLSearchParams(window.location.search);
    const oauthError = params.get("error_description") || params.get("error");
    if (oauthError) setError(oauthError);
    return () => {
      active = false;
      sub.subscription.unsubscribe();
    };
  }, []);

  const userId = session?.user.id;
  useEffect(() => {
    if (!userId) return;
    let active = true;
    setLoading(true);
    loadProfile(userId)
      .then((p) => active && setProfile(p))
      .catch((e: Error) => active && setError(e.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [userId]);

  useEffect(() => {
    // Remove ?code=... from the address bar once Supabase has used it.
    if (session && window.location.search.includes("code=")) {
      window.history.replaceState(null, "", window.location.pathname + window.location.hash);
    }
  }, [session]);

  const signIn = useCallback(async (provider: Provider) => {
    setError(null);
    const { error: err } = await supabase.auth.signInWithOAuth({ provider, options: { redirectTo: redirectUrl() } });
    if (err) setError(err.message);
  }, []);

  const signOut = useCallback(async () => {
    await supabase.auth.signOut({ scope: "local" });
  }, []);

  return { session, profile, setProfile, loading, error, signIn, signOut };
}
