import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { Footer, Header } from "./components/Chrome";
import { Toast } from "./components/Toast";
import { useAuth } from "./hooks/useAuth";
import { useHashRoute } from "./hooks/useHashRoute";
import { useTheme } from "./hooks/useTheme";
import { EMPTY_FILTERS, parseFilters, serializeFilters, type Filters } from "./lib/filters";
import { JobsView } from "./views/JobsView";
import { MyJobsView } from "./views/MyJobsView";
import { SignInView } from "./views/SignInView";
import { StatusView } from "./views/StatusView";

const PREFILL_KEY = "jab-prefilled";
// The phone-number library is large, so profile screens load on demand.
const ProfileForm = lazy(() => import("./components/ProfileForm").then((m) => ({ default: m.ProfileForm })));
const ProfileView = lazy(() => import("./views/ProfileView").then((m) => ({ default: m.ProfileView })));
const Loading = () => <p className="muted" role="status">Loading…</p>;

export default function App() {
  const { theme, setTheme } = useTheme();
  const { session, profile, setProfile, loading, error, signIn, signOut } = useAuth();
  const { view, query, navigate } = useHashRoute();
  const [toast, setToast] = useState<string | null>(null);
  const [prefilled, setPrefilled] = useState(false);
  const onError = useCallback((message: string) => setToast(message), []);
  const closeToast = useCallback(() => setToast(null), []);

  const filters = useMemo(() => (view === "jobs" ? parseFilters(query) : EMPTY_FILTERS), [view, query]);
  const setFilters = useCallback((next: Filters) => navigate("jobs", serializeFilters(next)), [navigate]);

  // Pre-fill the search with the profile title once per browser session.
  useEffect(() => {
    if (view !== "jobs" || query || !profile?.profile_title || sessionStorage.getItem(PREFILL_KEY)) return;
    sessionStorage.setItem(PREFILL_KEY, "1");
    setPrefilled(true);
    navigate("jobs", serializeFilters({ ...EMPTY_FILTERS, q: profile.profile_title }), true);
  }, [view, query, profile, navigate]);

  useEffect(() => {
    const titles: Record<string, string> = { jobs: "Jobs", saved: "Saved jobs", applied: "Applied jobs", profile: "Profile", status: "Source status" };
    document.title = session ? `${titles[view]} – Job Alert Bot` : "Job Alert Bot – IT jobs from company career pages";
  }, [view, session]);

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center">
        <p className="muted" role="status">Loading…</p>
      </div>
    );
  }

  if (!session) {
    return (
      <div className="flex min-h-screen flex-col">
        <Header theme={theme} setTheme={setTheme} />
        <main className="flex-1">
          <SignInView onSignIn={signIn} error={error} />
        </main>
        <Footer />
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="grid min-h-screen place-items-center px-4 text-center">
        <div>
          <p className="font-semibold">Your profile couldn't be loaded.</p>
          <p className="muted mt-1 text-sm">{error ?? "Check your connection and reload the page."}</p>
          <button type="button" className="btn-quiet mt-4" onClick={signOut}>Sign out</button>
        </div>
      </div>
    );
  }

  if (!profile.onboarded_at) {
    return (
      <div className="flex min-h-screen flex-col">
        <Header theme={theme} setTheme={setTheme} profile={null} />
        <main className="mx-auto w-full max-w-xl flex-1 px-4 py-10">
          <h1 className="text-3xl font-bold">Complete your profile</h1>
          <p className="muted mt-2">Check your name and, if you like, add your job title and mobile number. You can change these later.</p>
          <div className="surface mt-6 rounded-xl p-5 sm:p-6">
            <Suspense fallback={<Loading />}>
              <ProfileForm profile={profile} submitLabel="Save and see jobs" onSaved={setProfile} />
            </Suspense>
          </div>
          <button type="button" className="muted mt-4 text-sm underline underline-offset-2" onClick={signOut}>
            Sign out
          </button>
        </main>
        <Footer />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-panel focus:px-3 focus:py-2">
        Skip to content
      </a>
      <Header view={view} profile={profile} theme={theme} setTheme={setTheme} onNavigate={(v) => navigate(v)} />
      <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        {view === "jobs" && <JobsView filters={filters} onFilters={setFilters} onError={onError} prefilledFromProfile={prefilled} />}
        {(view === "saved" || view === "applied") && <MyJobsView kind={view} onError={onError} onBrowse={() => navigate("jobs")} />}
        {view === "profile" && (
          <Suspense fallback={<Loading />}>
            <ProfileView profile={profile} onSaved={setProfile} onSignOut={signOut} onError={onError} />
          </Suspense>
        )}
        {view === "status" && <StatusView onError={onError} />}
      </main>
      <Footer />
      <Toast message={toast} onClose={closeToast} />
    </div>
  );
}
