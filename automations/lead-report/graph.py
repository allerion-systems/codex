from __future__ import annotations

import base64
import json
from typing import Any

import msal
import requests

GRAPH = "https://graph.microsoft.com/v1.0"
SCOPE = ["https://graph.microsoft.com/.default"]
XLSX_MIME = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


class GraphClient:
    def __init__(self, tenant_id: str, client_id: str, client_secret: str):
        self._app = msal.ConfidentialClientApplication(
            client_id,
            authority=f"https://login.microsoftonline.com/{tenant_id}",
            client_credential=client_secret,
        )
        self._token: str | None = None

    def _bearer(self) -> str:
        if self._token is None:
            result = self._app.acquire_token_for_client(scopes=SCOPE)
            if "access_token" not in result:
                raise RuntimeError(
                    f"Token error: {result.get('error_description', result)}"
                )
            self._token = result["access_token"]
        return self._token

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._bearer()}",
            "ConsistencyLevel": "eventual",
        }

    def get(self, path_or_url: str, params: dict | None = None) -> Any:
        url = (
            path_or_url
            if path_or_url.startswith("http")
            else f"{GRAPH}{path_or_url}"
        )
        r = requests.get(
            url, headers=self._headers(), params=params, timeout=30
        )
        r.raise_for_status()
        return r.json()

    def post(self, path: str, body: dict) -> Any:
        headers = {**self._headers(), "Content-Type": "application/json"}
        r = requests.post(
            f"{GRAPH}{path}",
            headers=headers,
            data=json.dumps(body),
            timeout=30,
        )
        r.raise_for_status()
        return r.json() if r.text else {}

    def create_teams_event(
        self,
        organizer_upn: str,
        subject: str,
        html_body: str,
        start_iso: str,
        end_iso: str,
        tz: str,
        attendee_email: str,
        attendee_name: str,
        attachment_name: str,
        attachment_bytes: bytes,
    ) -> dict:
        body = {
            "subject": subject,
            "body": {"contentType": "HTML", "content": html_body},
            "start": {"dateTime": start_iso, "timeZone": tz},
            "end": {"dateTime": end_iso, "timeZone": tz},
            "attendees": [
                {
                    "emailAddress": {
                        "address": attendee_email,
                        "name": attendee_name,
                    },
                    "type": "required",
                }
            ],
            "isOnlineMeeting": True,
            "onlineMeetingProvider": "teamsForBusiness",
            "attachments": [
                {
                    "@odata.type": "#microsoft.graph.fileAttachment",
                    "name": attachment_name,
                    "contentType": XLSX_MIME,
                    "contentBytes": base64.b64encode(
                        attachment_bytes
                    ).decode("ascii"),
                }
            ],
        }
        return self.post(f"/users/{organizer_upn}/events", body)
