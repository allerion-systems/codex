from __future__ import annotations

import datetime as dt
from typing import Iterable

from graph import GraphClient


def count_lead_emails(
    graph: GraphClient,
    mailbox: str,
    since: dt.datetime,
    keywords: Iterable[str],
) -> int:
    iso = since.astimezone(dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    subject_clauses = " or ".join(
        f"contains(subject, '{k}')" for k in keywords
    )
    filter_q = (
        f"receivedDateTime ge {iso} and ({subject_clauses})"
    )
    count = 0
    url: str | None = f"/users/{mailbox}/messages"
    params: dict | None = {
        "$filter": filter_q,
        "$select": "id",
        "$top": 100,
    }
    while url:
        data = graph.get(url, params=params)
        count += len(data.get("value", []))
        url = data.get("@odata.nextLink")
        params = None
    return count
