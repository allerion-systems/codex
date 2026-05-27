from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import config
from email_intake import count_lead_emails
from graph import GraphClient
from jobnimbus import JobNimbusClient
from report import aggregate_by_stage, build_html_body, build_workbook

LEAD_EMAIL_KEYWORDS = (
    "new lead",
    "website lead",
    "roofr",
    "free estimate",
    "quote request",
)


def _meeting_window(cfg: config.Config) -> tuple[dt.datetime, dt.datetime, dt.date]:
    tz = ZoneInfo(cfg.timezone)
    now_local = dt.datetime.now(tz)
    hh, mm = (int(part) for part in cfg.meeting_local_time.split(":"))
    start = now_local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if start <= now_local:
        start = start + dt.timedelta(days=1)
    return start, start + dt.timedelta(minutes=15), start.date()


def main() -> None:
    cfg = config.load()
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(
        hours=cfg.lookback_hours
    )

    jn = JobNimbusClient(cfg.jobnimbus_api_key)
    contacts = list(jn.contacts())
    jobs = list(jn.jobs())

    summary = aggregate_by_stage(jobs)
    new_leads = [
        c
        for c in contacts
        if isinstance(c.get("date_created"), (int, float))
        and dt.datetime.fromtimestamp(
            c["date_created"], tz=dt.timezone.utc
        )
        >= since
    ]
    new_leads.sort(key=lambda c: c.get("date_created", 0), reverse=True)

    graph = GraphClient(
        cfg.ms_tenant_id, cfg.ms_client_id, cfg.ms_client_secret
    )
    email_lead_count = count_lead_emails(
        graph, cfg.organizer_upn, since, LEAD_EMAIL_KEYWORDS
    )

    start, end, report_date = _meeting_window(cfg)
    xlsx_bytes = build_workbook(
        report_date, summary, new_leads, email_lead_count
    )
    html = build_html_body(
        report_date, summary, len(new_leads), email_lead_count
    )

    event = graph.create_teams_event(
        organizer_upn=cfg.organizer_upn,
        subject=f"Daily Lead Pipeline Review — {report_date.isoformat()}",
        html_body=html,
        start_iso=start.strftime("%Y-%m-%dT%H:%M:%S"),
        end_iso=end.strftime("%Y-%m-%dT%H:%M:%S"),
        tz=cfg.timezone,
        attendee_email=cfg.recipient_email,
        attendee_name=cfg.recipient_name,
        attachment_name=f"lead-pipeline-{report_date.isoformat()}.xlsx",
        attachment_bytes=xlsx_bytes,
    )
    print(
        f"Created meeting id={event.get('id')} "
        f"subject={event.get('subject')}"
    )


if __name__ == "__main__":
    main()
