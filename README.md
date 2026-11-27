# Bellhaven CRM Reconciliation

This project reconciles Bellhaven Senior Living communities listed on the public website with accounts in the CRM sandbox. The website is treated as the source of truth for Bellhaven's current communities. The CRM is treated as the operational system that must be corrected carefully because accounts may be missing, renamed, duplicated, stale, or linked to the wrong parent company.

The workflow is human-in-the-loop: the scraper and matcher create evidence-backed proposals, but no CRM change is made until a reviewer approves it in the local review application.

## Architecture

![Bellhaven reconciliation architecture](docs/architecture.png)

The editable PlantUML source is [`docs/architecture.puml`](docs/architecture.puml). The flow is:

```text
Bellhaven website -> scraper -> data/locations.json
       -> CRM API reader -> matcher and evidence scoring
       -> CHOW billing safety rule -> data/proposals.json
       -> review grid -> approve or reject
       -> approved CRM API write / rejected local decision
       -> JSON logs, metrics, and audit artifacts
```

## What the project does

The scraper reads all paginated community-directory pages and detail pages. For every Bellhaven location it stores the source URL, name, street address, city, state, ZIP code, and care offerings in `data/locations.json`. The matcher normalizes names and addresses by lowercasing them and removing punctuation, then compares ZIP, city, state, street address, and name similarity. ZIP and city are strong evidence. Name similarity helps detect renames, but a name alone is never enough to change an account. This prevents false matches such as Amberly Care Center in Grand Rapids, Michigan being confused with Bellhaven's Amberly Manor in Hudson, Ohio.

The system classifies differences as confident matches, field updates, direct re-parenting, CHOW/new-account cases, missing CRM accounts, stale Bellhaven accounts, or duplicate candidates. Every proposal stores the website evidence, CRM evidence, score, target change, action, and stable idempotency key.

## CHOW billing rule

Before changing a facility's parent, the pipeline checks `lifetime_revenue` and `outstanding_ar`. If both values are greater than zero, the old account is preserved, a new account is created under the correct Bellhaven parent, and `chow_current_account` on the old account is set to the new account ID. If either value is zero, the existing account can be re-parented directly. The review grid displays the billing evidence before approval. There is no delete or merge operation.

## Review application

The review UI presents proposals in a compact grid. A reviewer can filter by decision or action, search by facility/account, sort the queue, and open a proposal to see its details. The detail view shows website evidence, CRM evidence, match evidence, billing safety values, and the proposed API change.

![Review queue grid](docs/screenshots/review-grid.png)

![Proposal details](docs/screenshots/review-modal.png)

Approve performs the proposed CRM API write and records the decision with a timestamp. Reject records the decision locally and leaves the CRM unchanged. The flow was validated with a safe Maplewood update and an Alliance rejection: the approved record showed the updated note and timestamp in the CRM API, while the rejected record remained unchanged.

## Repository structure

```text
bellhaven-crm-reconciliation/
├── src/
│   ├── scraper.py          Website scraper
│   ├── crm_client.py       Authenticated CRM API client
│   ├── matcher.py          Matching and evidence scoring
│   ├── chow.py             Billing safety rule
│   ├── proposals.py        Proposal generation and idempotency
│   ├── config.py           Environment configuration
│   ├── pipeline.py         Reconciliation entry point
│   ├── review_app.py       Local approval/rejection UI
│   ├── seed_demo_queue.py  Creates two pending demo records
│   ├── logging_config.py   Structured JSON logging
│   └── monitoring.py       Run metrics and health checks
├── tests/                  Unit tests
├── data/                   JSON state, logs, metrics, and audit output
├── docs/                   PlantUML, architecture image, and screenshots
├── schedule/               GitHub Actions and cron examples
├── .env.example
└── requirements.txt
```

## Windows setup

Run these commands from Command Prompt in the repository root:

```cmd
cd /d C:\Users\Jatin\bellhaven-crm-reconciliation
py -m venv .venv
call .venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env.dev
```

Edit `.env.dev` and add the personal sandbox token. The token must stay in the ignored environment file or a deployment secret manager. Do not commit it, place it in screenshots, or include it in the demo recording. The configuration supports `dev`, `qa`, `cte`, and `prod` through `APP_ENV`.

```cmd
set APP_ENV=dev
```

## Run the reconciliation flow

Use module form (`python -m ...`) from the repository root so imports resolve correctly.

Scrape the website and validate the JSON:

```cmd
python -m src.scraper
python -m json.tool data\locations.json
```

The scraper should save 34 communities for this assessment copy.

Generate or refresh proposals:

```cmd
python -m src.pipeline
```

The pipeline reads the website snapshot and CRM accounts, applies matching and CHOW logic, and adds only new pending proposals. Run it again to demonstrate idempotency; previously decided proposal keys should not be proposed again. The pipeline emits `pipeline_started`, `pipeline_metrics_recorded`, and `pipeline_completed` events with a unique `run_id`.

Inspect operational artifacts:

```cmd
type data\pipeline.log
type data\run_metrics.json
python -m json.tool data\proposals.json
python -m src.monitoring
```

## Seed and run the local review UI

The seed script creates two safe pending records so the approval workflow can be demonstrated locally without waiting for the live pipeline to produce a new queue:

```cmd
python -m src.seed_demo_queue
python -m src.review_app
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Review a row, open its details, inspect the website/CRM/match/billing evidence, and click `Approve` or `Reject`. Stop the server with `Ctrl+C`. Refresh the page to see the decision recorded.

To validate an approved CRM write, use the account ID shown in the proposal:

```cmd
python -c "from src.crm_client import CRMClient; print(CRMClient().get_account('ACCOUNT_ID_HERE'))"
```

An approved record should show the changed field, note, and updated timestamp in the CRM response. A rejected proposal must leave the CRM record unchanged. The local queue records the decision and timestamp. The seed command is for demo/testing only and is not part of the daily scheduled job.

## Tests

```cmd
python -m unittest discover -s tests -v
python -m py_compile src\scraper.py src\crm_client.py src\matcher.py src\chow.py src\proposals.py src\pipeline.py src\review_app.py
```

Tests cover scraper parsing, HTML edge cases, normalization, match scoring, missing-account classification, CRM pagination and payloads, CHOW behavior, proposal generation, idempotency, and logging/monitoring behavior.

## Logging, monitoring, and scheduling

Pipeline execution writes structured JSON logs to `data\pipeline.log` and run metrics to `data\run_metrics.json`. Each run has a unique ID. Useful signals include scraped-location count, CRM accounts read, API errors, new proposals, proposal counts by classification, pending queue age, zero-location runs, unexpectedly large website changes, and approval/write failures.

The repository includes `schedule\bellhaven-reconcile.yml` for GitHub Actions and `schedule\cron.txt` for cron. The scheduler runs scraping and proposal generation; it never silently approves proposals. For production, logs and metrics would be sent to a centralized collector, with Slack, email, or PagerDuty alerts for failed runs, CRM API failures, zero scraped locations, abnormal volume changes, and proposals waiting too long.

The next hardening phase would add retries with exponential backoff, rate limiting, circuit breakers, queue-based processing, database-backed proposals, SSO/OIDC with JWT and role-based approval, secret-manager integration, and Checkmarx/Sonatype security and dependency scans.

## Completed assessment result

The completed audit processed 34 website communities and preserved an audit snapshot containing 35 proposals: 34 approved and 1 rejected. The historical result is stored in `data\proposal_audit_snapshot.json`; `data\proposals.json` is the live queue used for future idempotent runs.

## Demo recording checklist

For the approximately two-minute recording, show the project root and review grid, open a proposal to show website/CRM/match/billing evidence, approve one proposal, reject another, refresh the queue, and verify the approved account through the CRM browser or API. Do not show the token. Set the recording to “anyone with the link can view” and paste the video URL into the assessment form.
