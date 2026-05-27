from __future__ import annotations

from typing import Iterator

import requests

API_BASE = "https://app.jobnimbus.com/api1"


class JobNimbusClient:
    def __init__(self, api_key: str):
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
        )

    def _paged(self, path: str, size: int = 100) -> Iterator[dict]:
        offset = 0
        while True:
            r = self._session.get(
                f"{API_BASE}{path}",
                params={"size": size, "from": offset},
                timeout=30,
            )
            r.raise_for_status()
            results = r.json().get("results", [])
            if not results:
                return
            yield from results
            if len(results) < size:
                return
            offset += size

    def contacts(self) -> Iterator[dict]:
        return self._paged("/contacts")

    def jobs(self) -> Iterator[dict]:
        return self._paged("/jobs")
