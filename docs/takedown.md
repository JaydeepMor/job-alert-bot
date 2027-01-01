# Job removal (takedown) policy

Job Alert Bot shows a short summary of public job listings and links to the original posting. If you're
an employer or a job board and want your listings removed:

1. [Open a job removal request](https://github.com/JaydeepMor/job-alert-bot/issues/new?template=job-removal.yml)
   (no personal data in the issue, please).
2. We remove the listings, usually within a few days, and add the company or domain to
   [`config/blocklist.yml`](../config/blocklist.yml) so they aren't collected again.

If you'd rather we kept listing your jobs but with changes (for example a different link), say so in the
request. Requests about scams or misleading listings are handled the same way and take priority.

## For maintainers

- Add the company name (as shown on the site) to `companies:` or its domain to `url_domains:` in
  `config/blocklist.yml`, and remove its entry from `config/companies.yml` if it's there.
- Existing rows disappear after the next daily run: blocked jobs are no longer refreshed and are closed
  when their source is fully fetched, and old rows are deleted by the daily clean-up. To remove them
  immediately, run in the Supabase SQL editor: `delete from public.jobs where company = '<name>';`
