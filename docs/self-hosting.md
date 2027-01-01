# Running your own copy

Everything runs on free tiers: GitHub Actions (collector), GitHub Pages (website) and Supabase
(database and sign-in). Expect about 30–45 minutes for the first setup.

## 1. Fork and prepare the repository

1. Fork the repository and make it **public** (public repositories don't use your Actions minutes).
2. If your fork isn't named `job-alert-bot`, change `base` in `web/vite.config.ts` to `/<your-repo>/`.
3. Replace `JaydeepMor/job-alert-bot` in `aggregator/src/job_alert_bot/http.py` (User-Agent), the website
   links and `.github/CODEOWNERS` with your own.

## 2. Supabase

1. Create a project at [supabase.com](https://supabase.com/dashboard).
2. **Authentication → URL Configuration:** Site URL `https://<you>.github.io/<repo>/`; Redirect URLs
   `https://<you>.github.io/<repo>/**` and `http://localhost:5173/**`.
3. **Authentication → Sign In / Providers:** turn off Email, Phone, anonymous sign-ins and manual linking.
   Keep "Allow new users to sign up" on. Copy the **Callback URL** shown under Google.
4. **Project Settings → Database:** turn on "Enforce SSL".
5. Note the **Project URL**, the **publishable key** (`sb_publishable_…`), and the **Session pooler**
   connection string (Connect → Connection string, with your database password filled in).

## 3. Google and GitHub sign-in

**Google** ([Cloud Console](https://console.cloud.google.com) → Google Auth Platform):
1. Create a project, then *Get started*: app name, support email, audience **External**, contact email.
2. *Branding:* home page `https://<you>.github.io/<repo>/`, privacy policy `…/privacy/`, terms `…/terms/`,
   authorised domains `<you>.github.io` and `<project-ref>.supabase.co`. Don't upload a logo (it triggers
   a brand review).
3. *Data Access:* only `openid`, `userinfo.email`, `userinfo.profile`.
4. *Clients → Create client → Web application:* JavaScript origins `https://<you>.github.io` and
   `http://localhost:5173`; redirect URI = the Supabase callback URL. Copy the client ID and secret.
5. *Audience → Publish app.*
6. In Supabase, enable **Google** and paste the client ID and secret.

**GitHub** ([Developer settings → OAuth Apps](https://github.com/settings/developers) → New OAuth App):
homepage `https://<you>.github.io/<repo>/`, callback URL = the Supabase callback URL. Generate a client
secret and paste both values into Supabase → **GitHub** provider.

## 4. Repository settings

1. **Settings → Environments → New environment `production`**, deployment branches: *Selected* → `main`.
   Add these **environment secrets**:
   - `SUPABASE_DB_URL` (required): the Session pooler connection string.
   - `USAJOBS_API_KEY` and `CONTACT_EMAIL` (optional): from [developer.usajobs.gov](https://developer.usajobs.gov/apirequest/);
     `CONTACT_EMAIL` must be the email you registered with.
   - `HIMALAYAS_API_KEY` (optional): higher rate limits.
2. **Settings → Secrets and variables → Actions → Variables:**
   - `SUPABASE_URL`: the Project URL, e.g. `https://abcd.supabase.co` (no path).
   - `SUPABASE_PUBLISHABLE_KEY`: the publishable key (it's public by design).
   - `DONATE_ENABLED`: `false`, or `true` to show the donation link.
   - `PAYPAL_URL`: your PayPal.Me or PayPal donate link (only used when `DONATE_ENABLED` is `true`).
3. **Settings → Pages → Source: GitHub Actions.**
4. **Settings → Actions → General:** allow only GitHub-created actions and require SHA pinning;
   require approval for all external contributors; workflow permissions read-only.
5. **Settings → Advanced Security:** enable private vulnerability reporting, Dependabot alerts and
   security updates, secret scanning and push protection.

## 5. First run

1. **Actions → Database migrations → Run workflow** (creates the tables).
2. **Actions → Collect jobs → Run workflow** (takes a few minutes).
3. **Actions → Deploy website → Run workflow.** The site appears at `https://<you>.github.io/<repo>/`.

After that, collection runs daily at 08:00 IST and the site redeploys after each run.

## Local development

```bash
set -a; . ~/.config/job-alert-bot/secrets.env; set +a     # a file with SUPABASE_DB_URL etc., outside the repo
cd aggregator && .venv/bin/python -m job_alert_bot collect --dry-run
cd ../web && cp .env.example .env.local && npm run dev     # fill in VITE_SUPABASE_URL and the publishable key
```

## Donations (optional)

The website shows a **Support** link only when the `DONATE_ENABLED` variable is `true` and `PAYPAL_URL`
is a valid `https://paypal.me/...` or `https://www.paypal.com/...` link. After changing either, run
**Deploy website** (or wait for the next daily run). To show GitHub's *Sponsor* button on the repository
too, add `.github/FUNDING.yml` with `custom: ["https://paypal.me/<you>"]`.
