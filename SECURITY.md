# Security policy

## Reporting a vulnerability

Please **don't open a public issue**. Report it privately through
[GitHub's private vulnerability reporting](https://github.com/JaydeepMor/job-alert-bot/security/advisories/new).
Include what you found, how to reproduce it, and the impact you expect. You'll get a reply within a few
days. Please give us reasonable time to fix it before disclosing it publicly.

In scope: the website, the Supabase database rules and functions in `supabase/migrations/`, the
collector, and the GitHub workflows. Please don't run automated scanners against Supabase or GitHub
infrastructure, access other people's data, or degrade the service while testing.

## How the project is protected

- Row Level Security on every table; signed-in users can read jobs and only their own profile and saved jobs.
- Only Google and GitHub sign-in; email/password and anonymous sign-ins are disabled.
- The database connection string is stored only in the GitHub `production` environment, restricted to `main`.
- Workflows use least-privilege `permissions`, only GitHub-made actions pinned to full commit SHAs, and
  hash-pinned Python dependencies. Fork pull requests never receive secrets.
- Secret scanning with push protection, Dependabot alerts and security updates are enabled.
- External job text is stored and rendered as plain text, and the site uses a strict Content Security Policy.
