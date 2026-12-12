# AdYield local workspace

## Web dashboard

Run from the project root with Node.js 20+, npm, Python 3.10+ with development headers, uv and a C++20 compiler.

```bash
uv venv
uv pip install ./core -r api/requirements.txt
npm ci --prefix web
npm run build --prefix web
.venv/bin/uvicorn api.app:app --host 127.0.0.1 --port 8123
```

Open [AdYield](http://127.0.0.1:8123). The landing page explains the audit rules and limitations and offers downloadable CSV headers. [Explore the sample](http://127.0.0.1:8123/?view=sample) for a synthetic two-week example or [open the dashboard](http://127.0.0.1:8123/?view=dashboard) for your latest report. Choose **New audit** for your data. For the smaller worked example use both files in fixtures, INR, target CPA 200, 14 days, 29 November 2026, event Trial signup, unrelated phrases `careers, jobs`, and verified tracking. Review a term to dismiss it or approve a manual exclusion. Reopen a decision to undo it.

This is a single-user service without authentication. Keep it bound to loopback. Uploaded CSV copies are temporary. Reports, flagged terms, filenames, settings and decisions persist unencrypted in `.local/audits.sqlite3`. Stop the server before backing up or removing that file. The latest distinct import is editable. Repeating identical inputs reopens the saved result. The sample is always separate. Use one account per workspace and confirm that your latest upload contains the newest evidence before export. No Google Ads changes are made.

After changing the frontend, rebuild it. After changing the core, reinstall it with `uv pip install --reinstall ./core`. Restart the service after backend changes.

```bash
uv pip install httpx
.venv/bin/python -m unittest api.test_app
.venv/bin/python -m unittest discover -s core/tests
```

## Command-line audit

Run a review of daily search terms on your own machine. The command prints a JSON report. It never connects to an advertising account.

### Try the sample

Use Python 3.10+ with development headers and a C++20 compiler. From this directory, install with `uv venv && uv pip install ./core` or use `python -m pip install ./core` inside an activated virtual environment. Reinstall after source changes.

```bash
source .venv/bin/activate
adyield fixtures/terms.csv --campaigns fixtures/campaigns.csv \
  --as-of 2026-11-29 --lag-days 14 --target-micros 200000000 \
  --event trial --currency INR --mode binary_verified \
  --tracking-verified --unrelated careers --unrelated jobs
```

The fixture assumes verified binary outcomes. It should show one ₹600 finding for “invoice software careers”. The report covers ₹2,000 of ₹2,500 mature campaign spend. ₹80 is still pending. The ₹600 is spend to review. Savings require follow-up.

### Review and export

Read the campaign, ad group, spelling, dates and reasons first. To export a reviewed exact exclusion, repeat the same command with `--approve ID --export reviewed.csv`, replacing ID with its approval_id. Repeat --approve for each selection. Keep the input files unchanged. A new file, goal or rule version can change the IDs. The command rejects stale or duplicate IDs and existing output paths. Inspection-only rows cannot be exported.

The CSV is for manual review. Check for newer conversions and confirm the intended scope in Google Ads before making any changes. The CLI stores no decisions between runs. Reports and exports contain potentially sensitive search terms.

### Use your own data

- Provide one account, currency, selected action and network scope per run. Use account-local dates. Convert your export to the [term columns](fixtures/terms.csv) and optionally [campaign columns](fixtures/campaigns.csv). The CLI trusts the declared scope. Use matching filters and date windows.
- Supply nonnegative integer micros (1 currency unit = 1,000,000 micros), daily ISO dates and unique daily facts. Blank events mean unknown. Use a decimal point for fractional action credit. Optional impressions must cover clicks.
- Use comma or tab delimiters and UTF-8 or BOM-marked UTF-16. Limits are 10 MiB per file and 100,000 total records.
- Default mode is action_credit. Use unknown for blended goals. Only supply --tracking-verified after checking tracking. Only use binary_verified for independently verified one-success-per-click outcomes.
- Add --unrelated once per confirmed irrelevant phrase and --protect once per protected phrase. Free trial is protected by default. Without confirmed mismatches, findings stay inspection-only.

Run `python -m unittest discover -s core/tests` from the project root. See the [mathematical model](mathematical.md) and [product blueprint](AdYield-Founder-and-Engineering-Blueprint.md).
