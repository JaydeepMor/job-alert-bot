# Job Alert Bot

**Free, open-source IT job search built from companies' own career pages.**
Live site: **https://jaydeepmor.github.io/job-alert-bot/** (sign in with Google or GitHub).

Job Alert Bot collects IT jobs once a day from public job-board APIs and shows the last 30 days
in one place, for **India, the USA, the UK, the EU (including Germany), New Zealand, the UAE and Russia**.
You can filter by job title, skills, country, remote/hybrid/on-site, role and experience level,
save jobs and mark the ones you applied to.

- Software engineering, data, AI/ML, QA, DevOps/SRE/platform, security/DevSecOps, IT infrastructure,
  technical support, UX/UI design, product and engineering management.
- Each listing shows the title, company, location, work mode, posting date and a short extract, with an
  **Apply** link that opens the employer's page in a new tab.
- Results are ranked by how well the title and skills match your search, then by date. There's no
  "profile score".
- No ads, no tracking, no emails, and no fees.

## How it works

```
 GitHub Actions (daily, 08:00 IST)          Supabase (free tier)              GitHub Pages
┌────────────────────────────────┐      ┌─────────────────────────┐      ┌────────────────────┐
│ aggregator/  (Python 3.14)     │      │ Postgres + Row Level     │      │ web/ (React, Vite, │
│  fetch → normalise → filter →  │ ───▶ │ Security, Auth (Google,  │ ◀─── │ Tailwind) static   │
│  dedupe → save, report status  │      │ GitHub), search function │      │ site, login only   │
└────────────────────────────────┘      └─────────────────────────┘      └────────────────────┘
```

| Folder | What's in it |
|---|---|
| [`aggregator/`](aggregator/) | The collector: one adapter per source, location and role detection, tests |
| [`config/`](config/) | `companies.yml` (company boards), `sources.yml` (feeds and settings), `blocklist.yml` |
| [`supabase/migrations/`](supabase/migrations/) | Database schema, security rules and search function |
| [`web/`](web/) | The website |
| [`scripts/`](scripts/) | `probe_boards.py` to check new company boards, `build_geo_data.py` |
| [`docs/`](docs/) | [Sources and their terms](docs/sources.md), [self-hosting](docs/self-hosting.md), [takedown policy](docs/takedown.md) |

### Where the jobs come from

Only official APIs and feeds whose terms allow this use. No sites behind a login are accessed, and no
anti-bot measures are bypassed. Details and terms per source: [docs/sources.md](docs/sources.md).

- **Company job boards** on Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee and Personio
  (about 190 companies, listed in [`config/companies.yml`](config/companies.yml)).
- **Company career pages** that publish schema.org `JobPosting` data, when `robots.txt` allows it.
- **Feeds:** [USAJOBS](https://www.usajobs.gov/) (US federal jobs), [Arbeitnow](https://www.arbeitnow.com/),
  [Remote OK](https://remoteok.com/) and [Himalayas](https://himalayas.app/).

### Reliability

Websites change without notice, so the collector is built to contain breakage rather than hide it:

- Every source runs separately; one failing source never stops the others.
- Every field is read separately; a broken field is left empty and the job is kept. A job is dropped
  only when its title, company or link is missing.
- Requests time out, retry with back-off on rate limits and server errors (respecting `Retry-After`),
  and are paced per host.
- Each run records, per source, the status, job counts and how often each field was filled. The
  **Status** page on the site shows this, so a source that changed its format is noticed the same day.

## Security and privacy

- Job data is readable only by signed-in users; each user can read and change only their own profile,
  saved and applied jobs (Postgres Row Level Security, tested against the live database).
- Sign-in is Google or GitHub only. Email/password and anonymous sign-ins are disabled.
- The website holds only the **publishable** Supabase key, which is designed to be public. The database
  connection string lives only in the GitHub `production` environment, which only `main` can use.
- Job text from external sites is stored and shown as plain text (never as HTML), and the site ships a
  strict Content Security Policy.
- Personal data collected: name, email, photo link, and the optional title and mobile number. See the
  [privacy policy](https://jaydeepmor.github.io/job-alert-bot/privacy/).
- Found a vulnerability? Please report it privately, see [SECURITY.md](SECURITY.md).

## Running it locally

Requirements: Python 3.12+ (3.14 recommended) with [uv](https://docs.astral.sh/uv/), and Node.js 22.12+.

```bash
# Collector
cd aggregator
uv venv --python 3.14 .venv && uv pip install --python .venv/bin/python -e '.[dev]'
.venv/bin/pytest                                   # tests
.venv/bin/python -m job_alert_bot validate-config  # check config/*.yml
.venv/bin/python -m job_alert_bot collect --dry-run --only greenhouse:stripe remoteok

# Website (needs a Supabase project, see docs/self-hosting.md)
cd ../web
cp .env.example .env.local   # fill in the two public values
npm install && npm run dev
```

`collect --dry-run` fetches and processes everything without writing to a database. A real run needs
`SUPABASE_DB_URL` and applies migrations with `python -m job_alert_bot migrate`.

## GitHub Actions usage

Public repositories don't use the account's Actions minutes. The workflows are still capped so they'd
stay under 70% of the free 2,000 minutes a month even if they did count:

| Workflow | When | Time limit | Typical |
|---|---|---|---|
| `collect.yml` | daily at 08:00 IST | 25 min | 3–4 min |
| `deploy.yml` | after each collection and on website changes | 11 min | 1–2 min |
| `ci.yml` | on pull requests and pushes | 8 min per job | 2 min |
| `migrate.yml` | when `supabase/migrations/` changes | 5 min | < 1 min |

## Contributing

Adding a company usually takes one line in `config/companies.yml`. See [CONTRIBUTING.md](CONTRIBUTING.md).
Employers who want their listings removed can [open a removal request](docs/takedown.md).

## Support the project

The site is free. If it helped you, a **Support** link appears on the site when donations are enabled.

## Licence and credits

Code: [MIT](LICENSE). Job listings belong to their employers and sources, and each listing links to
the original. Location data: [GeoNames](https://www.geonames.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Font: [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/) (SIL Open Font License).
Job Alert Bot isn't affiliated with any employer, job board or ATS vendor. USAJOBS data is used under
its terms; this site is not operated, sponsored, approved or endorsed by the U.S. Office of Personnel Management.
