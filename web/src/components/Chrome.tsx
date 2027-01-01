import type { Theme } from "../hooks/useTheme";
import type { View } from "../hooks/useHashRoute";
import type { Profile } from "../lib/api";
import { Icon } from "./Icon";

const REPO = "https://github.com/JaydeepMor/job-alert-bot";
const NAV: { view: View; label: string }[] = [
  { view: "jobs", label: "Jobs" },
  { view: "saved", label: "Saved" },
  { view: "applied", label: "Applied" },
  { view: "status", label: "Status" },
];
const THEME_NEXT: Record<Theme, Theme> = { system: "light", light: "dark", dark: "system" };
const THEME_LABEL: Record<Theme, string> = { system: "Theme: match device", light: "Theme: light", dark: "Theme: dark" };
const THEME_ICON: Record<Theme, string> = { system: "monitor", light: "sun", dark: "moon" };

export function Wordmark() {
  return (
    <span className="inline-flex items-center gap-2.5 text-lg font-bold tracking-tight">
      <img src={`${import.meta.env.BASE_URL}favicon.svg`} alt="" className="size-7" />
      Job Alert Bot
    </span>
  );
}

function ThemeButton({ theme, setTheme }: { theme: Theme; setTheme: (t: Theme) => void }) {
  return (
    <button type="button" className="btn-quiet px-2.5" onClick={() => setTheme(THEME_NEXT[theme])} title={THEME_LABEL[theme]} aria-label={`${THEME_LABEL[theme]}. Change theme`}>
      <Icon name={THEME_ICON[theme]!} />
    </button>
  );
}

function DonateLink() {
  if (!__DONATE_URL__) return null;
  return (
    <a href={__DONATE_URL__} target="_blank" rel="noopener" className="btn-quiet px-2.5 sm:px-3.5">
      <Icon name="heart" className="size-4 text-danger" />
      <span className="hidden sm:inline">Support</span>
      <span className="sr-only sm:hidden">Support this project with a donation (PayPal, opens in a new tab)</span>
    </a>
  );
}

interface HeaderProps {
  view?: View;
  profile?: Profile | null;
  theme: Theme;
  setTheme: (t: Theme) => void;
  onNavigate?: (view: View) => void;
}

export function Header({ view, profile, theme, setTheme, onNavigate }: HeaderProps) {
  const initial = (profile?.full_name ?? profile?.email ?? "?").trim().charAt(0).toUpperCase();
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-paper/90 backdrop-blur dark:border-night-line dark:bg-night/90">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3">
        <a href="#/jobs" className="shrink-0" aria-label="Job Alert Bot home">
          <Wordmark />
        </a>
        {onNavigate && (
          <nav aria-label="Main" className="order-last -mx-1 flex w-full gap-1 overflow-x-auto md:order-none md:mx-4 md:w-auto">
            {NAV.map((item) => (
              <a
                key={item.view}
                href={`#/${item.view}`}
                aria-current={view === item.view ? "page" : undefined}
                className={`rounded-lg px-3 py-1.5 text-sm font-semibold whitespace-nowrap ${
                  view === item.view ? "bg-ink text-white dark:bg-night-ink dark:text-night" : "hover:bg-ink/5 dark:hover:bg-white/5"
                }`}
              >
                {item.label}
              </a>
            ))}
          </nav>
        )}
        <div className="ml-auto flex items-center gap-2">
          <DonateLink />
          <ThemeButton theme={theme} setTheme={setTheme} />
          {profile && (
            <a href="#/profile" className="btn-quiet gap-2 px-1.5 py-1.5 sm:pr-3" aria-current={view === "profile" ? "page" : undefined}>
              {profile.avatar_url ? (
                <img src={profile.avatar_url} alt="" className="size-7 rounded-full" referrerPolicy="no-referrer" />
              ) : (
                <span className="grid size-7 place-items-center rounded-full bg-ink text-sm text-white dark:bg-night-ink dark:text-night">{initial}</span>
              )}
              <span className="hidden sm:inline">Profile</span>
            </a>
          )}
        </div>
      </div>
    </header>
  );
}

export function Footer() {
  const base = import.meta.env.BASE_URL;
  return (
    <footer className="mt-16 border-t border-line dark:border-night-line">
      <div className="muted mx-auto grid max-w-7xl gap-6 px-4 py-8 text-sm sm:grid-cols-[2fr_1fr]">
        <div className="max-w-prose space-y-2 leading-relaxed">
          <p>
            Jobs come from companies' public job boards (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio) and from{" "}
            <a className="underline underline-offset-2" href="https://www.usajobs.gov/" target="_blank" rel="noopener">USAJOBS</a>,{" "}
            <a className="underline underline-offset-2" href="https://www.arbeitnow.com/" target="_blank" rel="noopener">Arbeitnow</a>,{" "}
            <a className="underline underline-offset-2" href="https://remoteok.com/" target="_blank" rel="noopener">Remote OK</a> and{" "}
            <a className="underline underline-offset-2" href="https://himalayas.app/" target="_blank" rel="noopener">Himalayas</a>. Always check details on the employer's page before applying.
          </p>
          <p>
            Location data from{" "}
            <a className="underline underline-offset-2" href="https://www.geonames.org/" target="_blank" rel="noopener">GeoNames</a> (CC BY 4.0). Job Alert Bot isn't affiliated with any employer or job board.
          </p>
        </div>
        <ul className="space-y-1.5 sm:text-right">
          <li><a className="underline underline-offset-2" href={`${base}privacy/`}>Privacy policy</a></li>
          <li><a className="underline underline-offset-2" href={`${base}terms/`}>Terms and job removal</a></li>
          <li><a className="underline underline-offset-2" href={REPO} target="_blank" rel="noopener">Source code (MIT)</a></li>
          <li><a className="underline underline-offset-2" href={`${REPO}/issues`} target="_blank" rel="noopener">Report a problem</a></li>
        </ul>
      </div>
    </footer>
  );
}
