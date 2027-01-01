# Job Alert Bot – aggregator

The Python collector behind [Job Alert Bot](https://jaydeepmor.github.io/job-alert-bot/).
It fetches IT jobs from public job-board APIs, normalises them, and saves them to Supabase.

See the [main README](../README.md) for setup, and [CONTRIBUTING.md](../CONTRIBUTING.md) to add sources.

```bash
uv venv --python 3.14 .venv && uv pip install -e '.[dev]'
.venv/bin/python -m job_alert_bot validate-config
.venv/bin/python -m job_alert_bot collect --dry-run --only greenhouse:stripe
.venv/bin/pytest
```
