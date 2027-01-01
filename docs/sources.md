# Sources and their terms

Reviewed on 1 January 2027. Nothing here is legal advice; re-check a source's terms before enabling it
or changing how its data is shown.

All requests identify the project (`JobAlertBot/1.0 (+https://github.com/JaydeepMor/job-alert-bot)`),
are paced per host and retried politely. The site stores only the title, company, location, work mode,
dates, a short plain-text extract (at most 500 characters, contact details removed) and the link, for at
most 30 days (saved jobs: 90 days).

## Enabled

| Source | What it is | Terms that matter | How we comply |
|---|---|---|---|
| Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio | Public job-board APIs that ATS vendors publish so companies' open jobs can be shown outside their careers page | Public, unauthenticated endpoints meant for embedding job lists | One request per company per day; links go to the employer's own posting |
| Career pages (`jsonld`) | schema.org `JobPosting` data that sites publish for search engines | The site's `robots.txt` and terms | `robots.txt` is checked before every page; only pages listed in `companies.yml` are fetched |
| [USAJOBS](https://developer.usajobs.gov/guides/terms-of-service) | Official US federal jobs API (key required) | Public data may be copied, stored and published for commercial or non-commercial use; attribution encouraged; don't imply OPM endorsement; keys must stay confidential | Source is credited on each job, with the OPM disclaimer in the terms; key is a GitHub secret |
| [Arbeitnow](https://www.arbeitnow.com/blog/job-board-api) | Free job board API, mostly Germany and Europe | Free for non-commercial use; commercial use needs a paid agreement | The site is free and non-commercial; source is credited and linked |
| [Remote OK](https://remoteok.com/api) | Remote jobs API | Link back to the job on Remote OK (no `nofollow`) and mention Remote OK as the source; don't use its logo | Apply links go to the Remote OK page; "Listed on Remote OK" is shown; no logo |
| [Himalayas](https://himalayas.app/api) | Remote jobs API | Visible link to the job on Himalayas using `applicationLink` unchanged; remove jobs once they expire; don't pass jobs on to other boards or feeds; respect rate limits | Apply links use `applicationLink`; "Listed on Himalayas" is shown; `expiryDate` is stored and expired jobs are hidden and deleted; no feeds or structured data are published |

## Not used

| Source | Why |
|---|---|
| [Adzuna](https://developer.adzuna.com/docs/terms_of_service) | Implemented but **disabled**: its terms require a commercial licence when listings are shown behind a login, which this site does. Enable only with a licence (`config/sources.yml`), and then show the "Adzuna" attribution its terms require. |
| [Remotive](https://github.com/remotive-com/remote-jobs-api) | Its terms forbid displaying its jobs in a way that collects sign-ups, and this site requires sign-in. |
| [hh.ru](https://dev.hh.ru/admin/developer_agreement) | Its developer terms allow the data only for registered hh.ru users and forbid building a database that serves it to others (clauses 4.3 and 4.6). |
| Jooble | No API terms found, and its site terms forbid republishing content without written permission. |
| Reed | The key works, but no API terms were found; its website terms forbid copying for commercial use. Not implemented until its terms are confirmed. |
| Bundesagentur für Arbeit (Jobsuche) | No official API or terms; the documented endpoint is unofficial. |
| LinkedIn, Indeed, Naukri, Glassdoor, Seek and similar | Their terms forbid scraping or re-publishing. |
| Workday career sites | No public API; many block automated access. |
