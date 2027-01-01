# Contributing

Thanks for helping people find IT jobs faster. Contributions are welcome: new companies, new sources,
better location or role detection, fixes to the website, and documentation.

## Ground rules

- **Legal sources only.** Use official public APIs or structured data (schema.org `JobPosting`) whose
  terms allow this use. No scraping behind logins, no bypassing rate limits or bot protection, and no
  sites whose terms forbid automated access or re-publishing (for example LinkedIn, Indeed or Naukri).
- **No personal data or secrets** in code, config, tests or issues.
- **Short extracts only.** Don't store or show full job descriptions; the site links to the original.
- Be kind. See the [code of conduct](CODE_OF_CONDUCT.md).

## Add a company (most common)

1. Find the company's job board. The link usually shows the system and the board id:

   | System | Example link | `ats` | `board` |
   |---|---|---|---|
   | Greenhouse | `boards.greenhouse.io/acme` | `greenhouse` | `acme` |
   | Lever | `jobs.lever.co/acme` (EU: `jobs.eu.lever.co`) | `lever` (+ `region: eu`) | `acme` |
   | Ashby | `jobs.ashbyhq.com/acme` | `ashby` | `acme` |
   | SmartRecruiters | `jobs.smartrecruiters.com/Acme` | `smartrecruiters` | `Acme` |
   | Workable | `apply.workable.com/acme` | `workable` | `acme` |
   | Recruitee | `acme.recruitee.com` | `recruitee` | `acme` |
   | Personio | `acme.jobs.personio.de` | `personio` (+ `domain: com` for `.com`) | `acme` |
   | Career page with JobPosting data | `https://acme.com/careers` | `jsonld` (+ `pages: [...]`) | `acme` |

2. Check it:

   ```bash
   echo "greenhouse acme Acme Inc" > /tmp/candidates.txt
   aggregator/.venv/bin/python scripts/probe_boards.py /tmp/candidates.txt
   ```

3. Add one line to [`config/companies.yml`](config/companies.yml), keeping the list alphabetical:

   ```yaml
   - { name: "Acme Inc", ats: greenhouse, board: "acme" }
   ```

4. Run `aggregator/.venv/bin/python -m job_alert_bot validate-config` and open a pull request.

## Add a new source or ATS

1. Read the source's terms and link them in the pull request. Add a section to [docs/sources.md](docs/sources.md).
2. Add an adapter in `aggregator/src/job_alert_bot/sources/`: subclass `Source`, implement `fetch()`
   (raise `FetchError` on failure) and `parse()` (read every optional field through `f.get(...)` so one
   broken field doesn't lose the job).
3. Register it in `ATS_SOURCES` or `FEED_SOURCES`, and add tests in `aggregator/tests/test_sources.py`
   using a small, made-up payload (don't paste real job descriptions).
4. Respect the source's rate limits. Keep `priority` lower for aggregators than for direct company boards.

## Improve location, role or skill detection

- Locations: `aggregator/src/job_alert_bot/geo/` (aliases in `regions.py`), tests in `tests/test_geo.py`.
- Roles and levels: `classify.py`, tests in `tests/test_classify.py`.
- Skills: `skills.py`, tests in `tests/test_skills.py`.

Add a test for the case you're fixing.

## Development setup

```bash
cd aggregator && uv venv --python 3.14 .venv && uv pip install --python .venv/bin/python -e '.[dev]'
.venv/bin/pytest && .venv/bin/ruff check src tests ../scripts && .venv/bin/ruff format --check src tests ../scripts
cd ../web && npm ci && npm run typecheck && npm test
```

If you change Python dependencies, regenerate the locks:

```bash
cd aggregator
uv pip compile pyproject.toml --generate-hashes --python-version 3.14 --python-platform x86_64-unknown-linux-gnu -o requirements.lock
uv pip compile pyproject.toml --extra dev --generate-hashes --python-version 3.14 --python-platform x86_64-unknown-linux-gnu -o requirements-dev.lock
```

Database changes go in a new file in `supabase/migrations/` (never edit an applied one). Every table
in `public` must have Row Level Security enabled and explicit grants.

## Pull requests from forks

Workflows from first-time contributors need a maintainer's approval before they run, and they never
receive the repository's secrets. That's expected, not a problem with your change.
