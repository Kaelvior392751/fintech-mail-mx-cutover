"""Typed DNS migration workflow for a fintech mail domain."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class MxRecord:
    name: str
    content: str
    priority: int
    ttl: int = 3600


@dataclass(frozen=True)
class MailCutover:
    domain: str
    records: tuple[MxRecord, ...]
    zone_id: str | None = None


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, *, params: dict[str, Any] | None = None,
                body: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(3):
            response = requests.request(method, self.base_url + path, headers=headers,
                                        params=params, json=body, timeout=20)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                if response.status_code == 429 and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2 ** attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            if response.status_code >= 500 and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            return envelope
        raise InfraiError("REQUEST_REJECTED", {"message": "request did not complete"}, 500)

    def dns_domain_get(self, domain: str) -> dict[str, Any]:
        return self.request("GET", "/v1/dns/domain/get", params={"domain": domain})

    def dns_domain_add(self, domain: str) -> dict[str, Any]:
        return self.request("POST", "/v1/dns/domain/add", body={"domain": domain})

    def dns_record_upsert(self, record: dict[str, Any]) -> dict[str, Any]:
        # The public capability name for this write is dns.record.upsert.
        return self.request("PUT", "/v1/dns/record/upsert", body=record)

    def email_domain_list(self) -> dict[str, Any]:
        return self.request("GET", "/v1/email/domain/list")


def choose_cutover(records: tuple[MxRecord, ...]) -> tuple[MxRecord, ...]:
    """Keep MX priority order explicit; lower numbers receive mail first."""
    if not records or any(record.priority < 0 for record in records):
        raise ValueError("a cutover needs non-negative MX priorities")
    return tuple(sorted(records, key=lambda record: record.priority))


def publish_cutover(client: InfraiClient, cutover: MailCutover) -> dict[str, Any]:
    """Resolve a zone before writing records, then show configured outbound domains."""
    zone_response = client.dns_domain_get(cutover.domain)
    zone_id = cutover.zone_id or zone_response["data"]["zone_id"]
    for record in choose_cutover(cutover.records):
        client.dns_record_upsert({
            "zone_id": zone_id,
            "record_type": "MX",
            "name": record.name,
            "content": record.content,
            "ttl": record.ttl,
            "priority": record.priority,
        })
    outbound = client.email_domain_list()
    return {"domain": cutover.domain, "zone_id": zone_id, "email_domains": outbound["data"]}
