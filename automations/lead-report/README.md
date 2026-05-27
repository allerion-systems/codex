# Daily Lead Pipeline Report

Generates a daily lead pipeline report from JobNimbus and delivers it
to Scott Waldman as an Outlook calendar event that's an actual Teams
meeting — with the summary embedded in the meeting body and the
detailed spreadsheet attached.

## What it does

1. Pulls all contacts and jobs from JobNimbus via API.
2. Counts inbound lead emails landing in the organizer's Outlook
   inbox over the lookback window (catches RoofR / website-form
   notifications that arrive as email).
3. Aggregates open jobs by `status_name` (pipeline stage), with count
   and total pipeline value per stage.
4. Builds an `.xlsx` workbook with two sheets:
   - **Pipeline Summary** — count + value per stage, totals
   - **New Leads (24h)** — per-lead detail rows for the window
5. Creates an Outlook calendar event on the organizer's calendar,
   tomorrow at 09:00 in the configured timezone, as a Teams meeting,
   with Scott Waldman as a required attendee. The HTML body embeds
   the pipeline summary table; the workbook is attached.

## Setup

### 1. JobNimbus API key
- JobNimbus → Settings → API → create an API key.
- Add to the repo as a secret: `JOBNIMBUS_API_KEY`.

### 2. Microsoft Graph (Outlook + Teams)
The automation calls Graph with the app-only (client credentials)
flow, so it doesn't need a user signed in.

- In Entra ID (Azure AD), register a new app.
- Under **API permissions** add Microsoft Graph **Application**
  permissions:
  - `Calendars.ReadWrite`
  - `Mail.Read`
  - `OnlineMeetings.ReadWrite.All`
- Grant admin consent for the tenant.
- Create a client secret.
- (Required for Teams meetings created on a user's behalf) configure
  a Teams **application access policy** that grants this app the
  ability to create online meetings for `ORGANIZER_UPN`. Docs:
  https://learn.microsoft.com/graph/cloud-communication-online-meeting-application-access-policy

Add repo secrets:
- `MS_TENANT_ID`
- `MS_CLIENT_ID`
- `MS_CLIENT_SECRET`
- `ORGANIZER_UPN` — UPN of the mailbox that hosts the meeting (e.g.
  `dispatch@yourcompany.com`)
- `RECIPIENT_EMAIL` — Scott Waldman's email

Optional repo *variables* (with defaults):
- `RECIPIENT_NAME` — defaults to `Scott Waldman`
- `REPORT_TIMEZONE` — IANA tz, defaults to `America/New_York`
- `MEETING_LOCAL_TIME` — `HH:MM`, defaults to `09:00`
- `LOOKBACK_HOURS` — defaults to `24`

### 3. RoofR / website form leads
The recommended path is to keep the existing RoofR → JobNimbus
integration enabled, so leads from the website form land in
JobNimbus and get counted in the pipeline rollup. The email-keyword
scan in `email_intake.py` is a safety net for lead notifications
that hit the inbox but don't make it into the CRM.

Keywords scanned (in subject): `new lead`, `website lead`, `roofr`,
`free estimate`, `quote request`. Edit `LEAD_EMAIL_KEYWORDS` in
`daily_report.py` to tune.

### 4. Schedule
Default cron in `.github/workflows/daily-lead-report.yml` is
`0 12 * * *` (12:00 UTC daily — roughly 7–8 AM ET depending on DST).
Edit the workflow to taste, or run it ad-hoc with **Run workflow**.

## Run locally

```bash
cd automations/lead-report
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill in the values
set -a; source .env; set +a
python daily_report.py
```

## Files
- `daily_report.py` — orchestrator (entry point)
- `config.py` — env-var configuration
- `jobnimbus.py` — paginated JobNimbus REST client
- `graph.py` — Microsoft Graph wrapper (auth + create-event)
- `email_intake.py` — counts lead-keyword emails in the inbox
- `report.py` — stage aggregation, xlsx builder, HTML body builder
