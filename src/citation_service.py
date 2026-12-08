"""Collect property-management citations and archive the source manifest."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


base_url="https://api.infrai.cc/v1"
BASE_URL = base_url


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, api_key: str | None = None, opener=urlopen):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            BASE_URL + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(4):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        error = envelope.get("error", {})
                        raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                    return envelope.get("data", {})
            except HTTPError as exc:
                raw = exc.read().decode("utf-8")
                try:
                    envelope = json.loads(raw)
                except json.JSONDecodeError:
                    if exc.code == 429 and attempt < 3:
                        time.sleep(float(exc.headers.get("Retry-After", 2 ** attempt)))
                        continue
                    raise
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, exc.code)
                return envelope.get("data", {})
            except URLError:
                raise
        raise RuntimeError("request retry budget exhausted")

    def search(self, query: str) -> list[dict[str, Any]]:
        data = self.request("POST", "/web/search", {"query": query, "max_results": 5, "include_domains": [], "exclude_domains": []})
        return data if isinstance(data, list) else data.get("items", [])

    def scrape(self, url: str) -> dict[str, Any]:
        return self.request("POST", "/web/scrape", {"url": url, "format": "markdown"})

    def archive(self, bucket: str, key: str, manifest: dict[str, Any]) -> dict[str, Any]:
        encoded = base64.b64encode(json.dumps(manifest, sort_keys=True).encode()).decode()
        return self.request("PUT", f"/storage/object/put/{bucket}/{key}", {"data_base64": encoded, "content_type": "application/json"})


@dataclass(frozen=True)
class ResearchNote:
    property_id: str
    kind: str
    text: str
    source_url: str
    title: str = ""


def dedupe_citations(notes: list[ResearchNote]) -> list[ResearchNote]:
    """Keep the strongest note for each canonical source URL."""
    chosen: dict[str, ResearchNote] = {}
    for note in notes:
        key = note.source_url.strip().rstrip("/").lower()
        current = chosen.get(key)
        if current is None or (bool(note.title), len(note.text)) > (bool(current.title), len(current.text)):
            chosen[key] = note
    return list(chosen.values())


def collect_and_archive(client: InfraiClient, notes: list[ResearchNote], bucket: str = "property-research") -> dict[str, Any]:
    citations = dedupe_citations(notes)
    manifest = {
        "citations": [
            {
                "property_id": note.property_id,
                "kind": note.kind,
                "text": note.text,
                "source_url": note.source_url,
                "title": note.title,
            }
            for note in citations
        ]
    }
    encoded_manifest = json.dumps(manifest, sort_keys=True).encode("utf-8")
    archive_key = f"citations/{hashlib.sha256(encoded_manifest).hexdigest()}.json"
    client.archive(bucket, archive_key, manifest)
    return {"citation_count": len(citations), "archive_key": archive_key, "citations": citations}
