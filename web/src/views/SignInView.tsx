import type { Provider } from "../hooks/useAuth";

const SAMPLE = [
  { age: "Today", fresh: true, title: "DevOps Engineer", place: "Berlin, Germany", mode: "Hybrid" },
  { age: "2d", fresh: true, title: "Data Engineer", place: "Pune, India", mode: "On-site" },
  { age: "5d", fresh: false, title: "Frontend Developer", place: "Remote – EMEA", mode: "Remote" },
  { age: "9d", fresh: false, title: "QA Automation Engineer", place: "Auckland, New Zealand", mode: "Hybrid" },
];

function GoogleMark() {
  return (
    <svg viewBox="0 0 24 24" className="size-5" aria-hidden="true">
      <path fill="#4285F4" d="M22.6 12.3c0-.8-.1-1.5-.2-2.3H12v4.3h6a5.1 5.1 0 0 1-2.2 3.4v2.8h3.6c2.1-1.9 3.2-4.8 3.2-8.2z" />
      <path fill="#34A853" d="M12 23c3 0 5.5-1 7.4-2.7l-3.6-2.8c-1 .7-2.3 1.1-3.8 1.1-2.9 0-5.4-2-6.3-4.6H2v2.9A11 11 0 0 0 12 23z" />
      <path fill="#FBBC05" d="M5.7 14a6.6 6.6 0 0 1 0-4.2V6.9H2a11 11 0 0 0 0 9.9z" />
      <path fill="#EA4335" d="M12 5.4c1.6 0 3.1.6 4.3 1.7l3.2-3.2A11 11 0 0 0 2 6.9l3.7 2.9C6.6 7.3 9.1 5.4 12 5.4z" />
    </svg>
  );
}

function GitHubMark() {
  return (
    <svg viewBox="0 0 24 24" className="size-5" fill="currentColor" aria-hidden="true">
      <path d="M12 .5a11.5 11.5 0 0 0-3.6 22.4c.6.1.8-.3.8-.6v-2c-3.2.7-3.9-1.5-3.9-1.5-.5-1.3-1.3-1.7-1.3-1.7-1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.3-1.3-5.3-5.7 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.2 1.2a11 11 0 0 1 5.8 0c2.2-1.5 3.2-1.2 3.2-1.2.6 1.6.2 2.8.1 3.1.7.8 1.2 1.8 1.2 3.1 0 4.4-2.7 5.4-5.3 5.7.4.4.8 1.1.8 2.2v3.3c0 .3.2.7.8.6A11.5 11.5 0 0 0 12 .5z" />
    </svg>
  );
}

export function SignInView({ onSignIn, error }: { onSignIn: (p: Provider) => void; error: string | null }) {
  return (
    <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-10 sm:py-16 lg:grid-cols-[1.05fr_1fr]">
      <section aria-labelledby="hero-heading">
        <h1 id="hero-heading" className="max-w-xl text-4xl leading-[1.08] font-bold tracking-tight text-balance sm:text-5xl">
          IT jobs straight from company career pages.
        </h1>
        <p className="muted mt-5 max-w-lg text-lg leading-relaxed">
          Search openings in India, the USA, the UK, Europe, New Zealand, the UAE and Russia, ranked by how well they match your title and skills, newest first. Free and open source.
        </p>

        <div className="mt-8 flex max-w-sm flex-col gap-3">
          <button type="button" className="btn-quiet justify-start gap-3 px-4 py-3 text-base" onClick={() => onSignIn("google")}>
            <GoogleMark />
            Continue with Google
          </button>
          <button type="button" className="btn-quiet justify-start gap-3 px-4 py-3 text-base" onClick={() => onSignIn("github")}>
            <GitHubMark />
            Continue with GitHub
          </button>
        </div>
        {error && (
          <p role="alert" className="mt-4 max-w-sm text-sm text-danger">
            Sign-in didn't finish: {error}. Try again, or use the other provider.
          </p>
        )}
        <p className="muted mt-5 max-w-sm text-sm leading-relaxed">
          For people aged 18 or older. Signing in shares your name, email and photo from Google or GitHub; we never email you or show your details to anyone. By continuing you agree to the{" "}
          <a className="underline underline-offset-2" href={`${import.meta.env.BASE_URL}privacy/`}>
            privacy policy
          </a>{" "}
          and{" "}
          <a className="underline underline-offset-2" href={`${import.meta.env.BASE_URL}terms/`}>
            terms of use
          </a>
          .
        </p>
      </section>

      <figure className="surface rounded-2xl p-3 sm:p-4" aria-label="Example of how jobs are listed">
        <ul className="space-y-2" aria-hidden="true">
          {SAMPLE.map((row) => (
            <li key={row.title} className="grid grid-cols-[4.5rem_1fr] items-center gap-4 rounded-xl border border-line p-3 dark:border-night-line">
              <span className={`text-right font-bold tabular-nums ${row.age === "Today" ? "text-2xl" : "text-3xl"} ${row.fresh ? "text-signal-ink dark:text-signal" : ""}`}>{row.age}</span>
              <span className="min-w-0 border-l border-line pl-4 dark:border-night-line">
                <span className="block truncate font-bold">{row.title}</span>
                <span className="muted block truncate text-sm">
                  {row.place}, {row.mode.toLowerCase()}
                </span>
              </span>
            </li>
          ))}
        </ul>
        <figcaption className="muted px-1 pt-3 text-sm">Every listing shows how many days ago it was posted. Apply links open the employer's own page.</figcaption>
      </figure>
    </div>
  );
}
