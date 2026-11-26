# Bellhaven CRM Reconciliation

## Overview

Bellhaven Senior Living manages long-term care communities that may be acquired, renamed, duplicated, or moved between parent companies. These changes can make CRM ownership data inaccurate.

This project compares Bellhaven's public community website with CRM accounts and identifies data-quality differences. It scrapes current communities, matches them to CRM accounts, applies the billing-protection CHOW rule, creates review proposals, records run metadata, and supports repeatable scheduled execution.

The website is treated as the source of truth for the current list of Bellhaven communities. The project inspects the CRM broadly to find possible matches, but it changes only accounts that are supported by a Bellhaven website location.

## Business problem

Sales teams need to know whether a facility is independently owned or belongs to Bellhaven's corporate parent. Incorrect parent relationships can send outreach to the wrong organization and can create billing and contract problems.

The CRM may contain:

- Missing Bellhaven accounts
- Outdated facility names
- Outdated addresses or ZIP codes
- Incorrect care types
- Accounts under an incorrect parent company
- Duplicate accounts
- Accounts that no longer appear on the website

## End-to-end flow

```text
Bellhaven website
        ↓
Website scraper
        ↓
data/locations.json
        ↓
CRM API account reader
        ↓
Matching and evidence scoring
        ↓
CHOW billing safety rule
        ↓
data/proposals.json
        ↓
Approval workflow
        ↓
Approved CRM updates
        ↓
Logs, metrics, and audit data
```

The architecture source and preview are available here:

- `docs/architecture.puml`
- `docs/architecture.png`

## Matching approach

The matcher compares website locations and CRM accounts using:

1. ZIP code
2. City
3. State
4. Street address
5. Normalized name similarity

Text is normalized by converting it to lowercase and removing punctuation. This allows values such as `45 St. Lawrence Dr.` and `45 St Lawrence Dr` to be compared.

ZIP and city matches are strong evidence. Name similarity helps identify rebrands, but a name alone is never enough to change an account. For example, `Amberly Care Center` in Grand Rapids, Michigan is not matched to Bellhaven's `Amberly Manor` in Hudson, Ohio because the address, city, state, and parent company are different.

## CHOW billing rule

CHOW means change of ownership.

Before changing the parent of an existing CRM account, the pipeline checks:

- `lifetime_revenue`
- `outstanding_ar`

If both values are greater than zero:

1. Preserve the old account.
2. Create a new account under Bellhaven.
3. Set `chow_current_account` on the old account to the new account ID.

If either value is zero, the existing account can be re-parented directly.

### Example: Tiffin

The website listed `Bellhaven of Tiffin` at `45 St Lawrence Dr, Tiffin, OH 44883`. The CRM had the same facility under `Cedar Trail Communities`, with lifetime revenue of `$84,000` and outstanding AR of `$12,400`.

Because both billing values were greater than zero, the old account was preserved. A new Bellhaven account was created and the old account was linked through `chow_current_account`.

## Project structure

```text
bellhaven-crm-reconciliation/
│
├── src/
│   ├── scraper.py          Website scraping and extraction
│   ├── crm_client.py       CRM API client
│   ├── matcher.py          Matching and evidence scoring
│   ├── chow.py             Billing safety rule
│   ├── proposals.py        Proposal generation and stable keys
│   ├── config.py           Environment-specific configuration
│   ├── pipeline.py         Main reconciliation pipeline
│   ├── logging_config.py   Structured JSON logging
│   └── monitoring.py       Health checks and run metrics
│
├── tests/                  Unit tests
├── data/
│   ├── locations.json      Scraped website snapshot
│   ├── proposals.json      Live runtime proposal queue
│   ├── proposal_audit_snapshot.json
│   ├── run_metrics.json    Latest run metrics
│   └── pipeline.log        Structured runtime logs
│
├── docs/
│   ├── architecture.puml   Editable PlantUML source
│   └── architecture.png    Diagram preview
│
├── schedule/
├── .env.example
├── requirements.txt
└── run_pipeline.bat
```

## Configuration

Configuration is environment-specific:

```text
APP_ENV=dev  → .env.dev
APP_ENV=qa   → .env.qa
APP_ENV=cte  → .env.cte
APP_ENV=prod → .env.prod
```

Example configuration:

```text
APP_ENV=dev
BELLHAVEN_API_BASE_URL=https://analyst-assessment-production.up.railway.app/api/v1
BELLHAVEN_API_TOKEN=replace-with-your-token
```

The real token must remain in a local ignored `.env.dev` file or in a deployment secret manager. It must never be committed to GitHub.

## Windows setup

```cmd
git clone YOUR_REPOSITORY_URL
cd bellhaven-crm-reconciliation

py -m venv .venv
call .venv\Scripts\activate

pip install -r requirements.txt
copy .env.example .env.dev
```

Edit `.env.dev` and provide the CRM token.

## Running the project

Run the scraper:

```cmd
python -m src.scraper
```

The scraper collects all website communities and writes `data/locations.json`.

Generate proposals:

```cmd
python -m src.pipeline
```

The pipeline reads website locations and CRM accounts, matches records, applies the CHOW rule, and writes the live proposal queue.

Run the pipeline a second time to verify idempotency. Previously decided proposals should not be created again.

Run the Windows shortcut:

```cmd
run_pipeline.bat
```

## Testing

Run all tests:

```cmd
python -m unittest discover -s tests -v
```

The tests cover:

- Website directory parsing
- Detail-page parsing
- Address and name normalization
- Match scoring
- Missing-account detection
- CRM API pagination
- CRM update and create payloads
- CHOW behavior
- Proposal idempotency
- JSON log formatting

## Logging and monitoring

The pipeline writes structured JSON logs to `data/pipeline.log`. Each run includes a unique `run_id` so its events can be traced.

Example events include:

- `pipeline_started`
- `pipeline_metrics_recorded`
- `pipeline_completed`
- `pipeline_failed`

Run metrics are saved in `data/run_metrics.json` and include:

- Website locations scraped
- CRM accounts read
- New proposals created
- Total live proposals
- Timestamp

Run the health check:

```cmd
python -m src.monitoring
```

Recommended production alerts include failed runs, zero scraped locations, large unexpected changes in location count, CRM API errors, and proposals waiting for review too long.

## Scheduling

The repository includes:

- `run_pipeline.bat` for Windows execution
- `schedule/bellhaven-reconcile.yml` for GitHub Actions
- `schedule/cron.txt` for Linux cron scheduling

The scheduler runs scraping and proposal generation. It does not silently approve changes. Approval remains a separate controlled step.

## Audit results

The completed assessment run produced:

```text
34 website communities scraped
35 proposals generated
34 approved
1 rejected
```

The historical audit is preserved in:

```text
data/proposal_audit_snapshot.json
```

The live runtime queue is:

```text
data/proposals.json
```

## Git commit history

The project was built through incremental commits:

```text
Initialize project structure
Add Bellhaven website scraper
Add scraper parsing tests
Add CRM API client
Add CRM client tests
Add CRM account matching logic
Add CHOW billing safety rule
Add proposal generation and idempotency
Add environment-based configuration
Add structured JSON logging
Add daily reconciliation scheduling
Add pipeline metrics and health checks
Add PlantUML architecture diagram
Preserve reconciliation audit results
```

## AI usage

AI assistance was used to understand the requirements, break the work into stages, design the scraper and matching logic, implement and debug tests, reason through CHOW cases, add logging and monitoring, create scheduling configuration, and prepare documentation.

The implementation was checked by running the scraper, validating the JSON output, executing the unit tests, inspecting API responses, checking proposal decisions, and verifying final CRM records.

## Current limitation

The review UI is intentionally deferred in the current rebuild while the core pipeline, data rules, tests, logging, monitoring, scheduling, and documentation are completed. Before final submission, the approval interface should be restored or replaced with an equivalent approval workflow so CRM writes cannot occur without explicit human approval.

## Future improvements

- Add authenticated reviewer accounts
- Store proposals and decisions in a transactional database
- Add role-based approvals
- Add API retry and exponential backoff
- Add an outbox for partial-write recovery
- Add centralized logs and PagerDuty or Slack alerts
- Add mock CRM contract tests and end-to-end tests
- Deploy the pipeline and approval service behind HTTPS
- Store production secrets in a secret manager
