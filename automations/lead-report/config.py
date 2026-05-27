from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    jobnimbus_api_key: str
    ms_tenant_id: str
    ms_client_id: str
    ms_client_secret: str
    organizer_upn: str
    recipient_email: str
    recipient_name: str
    timezone: str
    meeting_local_time: str
    lookback_hours: int


REQUIRED = (
    "JOBNIMBUS_API_KEY",
    "MS_TENANT_ID",
    "MS_CLIENT_ID",
    "MS_CLIENT_SECRET",
    "ORGANIZER_UPN",
    "RECIPIENT_EMAIL",
)


def load() -> Config:
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        raise RuntimeError(
            "Missing required env vars: " + ", ".join(sorted(missing))
        )
    return Config(
        jobnimbus_api_key=os.environ["JOBNIMBUS_API_KEY"],
        ms_tenant_id=os.environ["MS_TENANT_ID"],
        ms_client_id=os.environ["MS_CLIENT_ID"],
        ms_client_secret=os.environ["MS_CLIENT_SECRET"],
        organizer_upn=os.environ["ORGANIZER_UPN"],
        recipient_email=os.environ["RECIPIENT_EMAIL"],
        recipient_name=os.environ.get("RECIPIENT_NAME", "Scott Waldman"),
        timezone=os.environ.get("REPORT_TIMEZONE", "America/New_York"),
        meeting_local_time=os.environ.get("MEETING_LOCAL_TIME", "09:00"),
        lookback_hours=int(os.environ.get("LOOKBACK_HOURS", "24")),
    )
