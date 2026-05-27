from __future__ import annotations

import datetime as dt
import io
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill(
    start_color="1F4E78", end_color="1F4E78", fill_type="solid"
)
HEADER_FONT = Font(color="FFFFFF", bold=True)
TOTAL_FILL = PatternFill(
    start_color="F0F0F0", end_color="F0F0F0", fill_type="solid"
)


def _stage_of(record: dict) -> str:
    raw = record.get("status_name") or record.get("status")
    return (raw.strip() if isinstance(raw, str) and raw.strip() else "Unknown")


def _value_of(record: dict) -> float:
    for key in ("approved_invoice_total", "estimate_total", "value"):
        v = record.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    return 0.0


def aggregate_by_stage(records: list[dict]) -> dict:
    counts: Counter[str] = Counter()
    values: dict[str, float] = {}
    for r in records:
        stage = _stage_of(r)
        counts[stage] += 1
        values[stage] = values.get(stage, 0.0) + _value_of(r)
    stages = sorted(
        counts.keys(), key=lambda s: (-counts[s], s.lower())
    )
    return {
        "stages": stages,
        "counts": dict(counts),
        "values": values,
        "total_count": sum(counts.values()),
        "total_value": sum(values.values()),
    }


def _name_of(c: dict) -> str:
    return (
        c.get("display_name")
        or f"{c.get('first_name', '')} {c.get('last_name', '')}".strip()
    )


def _phone_of(c: dict) -> str:
    return (
        c.get("mobile_phone")
        or c.get("home_phone")
        or c.get("work_phone")
        or ""
    )


def build_workbook(
    report_date: dt.date,
    summary: dict,
    new_leads: list[dict],
    email_lead_count: int,
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Pipeline Summary"

    ws["A1"] = f"Daily Lead Pipeline — {report_date.isoformat()}"
    ws["A1"].font = Font(size=14, bold=True)
    ws.merge_cells("A1:C1")

    for col, label in enumerate(
        ("Stage", "Count", "Pipeline Value ($)"), start=1
    ):
        cell = ws.cell(row=3, column=col, value=label)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for i, stage in enumerate(summary["stages"], start=4):
        ws.cell(row=i, column=1, value=stage)
        ws.cell(row=i, column=2, value=summary["counts"][stage])
        ws.cell(
            row=i,
            column=3,
            value=round(summary["values"].get(stage, 0.0), 2),
        )

    total_row = 4 + len(summary["stages"])
    for col, value in enumerate(
        (
            "TOTAL",
            summary["total_count"],
            round(summary["total_value"], 2),
        ),
        start=1,
    ):
        c = ws.cell(row=total_row, column=col, value=value)
        c.font = Font(bold=True)
        c.fill = TOTAL_FILL

    ws.cell(
        row=total_row + 2,
        column=1,
        value="Inbound lead emails (window)",
    )
    ws.cell(row=total_row + 2, column=2, value=email_lead_count)

    for col in range(1, 4):
        ws.column_dimensions[get_column_letter(col)].width = 28

    ws2 = wb.create_sheet("New Leads (24h)")
    headers = [
        "Name",
        "Stage",
        "Source",
        "Phone",
        "Email",
        "City",
        "State",
        "Created",
        "Value ($)",
    ]
    for j, h in enumerate(headers, start=1):
        cell = ws2.cell(row=1, column=j, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for i, r in enumerate(new_leads, start=2):
        ws2.cell(row=i, column=1, value=_name_of(r))
        ws2.cell(row=i, column=2, value=_stage_of(r))
        ws2.cell(
            row=i,
            column=3,
            value=r.get("source_name") or r.get("source") or "",
        )
        ws2.cell(row=i, column=4, value=_phone_of(r))
        ws2.cell(row=i, column=5, value=r.get("email") or "")
        ws2.cell(row=i, column=6, value=r.get("city") or "")
        ws2.cell(
            row=i,
            column=7,
            value=r.get("state_text") or r.get("state") or "",
        )
        created = r.get("date_created")
        if isinstance(created, (int, float)):
            ws2.cell(
                row=i,
                column=8,
                value=dt.datetime.fromtimestamp(
                    created, tz=dt.timezone.utc
                ).strftime("%Y-%m-%d %H:%M UTC"),
            )
        ws2.cell(row=i, column=9, value=round(_value_of(r), 2))

    for col in range(1, len(headers) + 1):
        ws2.column_dimensions[get_column_letter(col)].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_html_body(
    report_date: dt.date,
    summary: dict,
    new_lead_count: int,
    email_lead_count: int,
) -> str:
    rows = "".join(
        "<tr><td>{stage}</td>"
        "<td style='text-align:right'>{count}</td>"
        "<td style='text-align:right'>${value:,.2f}</td></tr>".format(
            stage=stage,
            count=summary["counts"][stage],
            value=summary["values"].get(stage, 0.0),
        )
        for stage in summary["stages"]
    )
    return (
        "<html><body style=\"font-family: 'Segoe UI', Arial, sans-serif;\">"
        f"<h2>Daily Lead Pipeline — {report_date.isoformat()}</h2>"
        f"<p><b>New leads (last 24h):</b> {new_lead_count} from CRM "
        f"+ {email_lead_count} inbound emails</p>"
        "<table cellpadding='6' cellspacing='0' border='1' "
        "style='border-collapse:collapse;'>"
        "<thead style='background:#1F4E78;color:#fff;'>"
        "<tr><th align='left'>Stage</th><th>Count</th>"
        "<th>Pipeline Value</th></tr></thead>"
        f"<tbody>{rows}"
        "<tr style='font-weight:bold;background:#f0f0f0;'>"
        "<td>TOTAL</td>"
        f"<td style='text-align:right'>{summary['total_count']}</td>"
        f"<td style='text-align:right'>${summary['total_value']:,.2f}</td>"
        "</tr></tbody></table>"
        "<p>Full lead detail is in the attached spreadsheet. "
        "Join the Teams meeting from this calendar event.</p>"
        "</body></html>"
    )
