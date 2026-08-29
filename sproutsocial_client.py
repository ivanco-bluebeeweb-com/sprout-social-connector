"""Thin HTTP client for Sprout Social API v1 + Bearer token auth.

Same "fail()-dict + ClientFail exception + generic request() helper"
shape as every other connector this session's *_client.py. Confirmed
against api.sproutsocial.com/docs, 2026-08-29:

- Base URL: https://api.sproutsocial.com/v1
- Auth header: Authorization: Bearer {access_token}
- customer_id-scoped: /v1/metadata/client (no customer_id needed),
  then /v1/{customer_id}/... for everything else (profiles, messages,
  publishing, analytics, tags).
"""
from __future__ import annotations

import json
from typing import Any

import httpx

SS_NOT_CONNECTED = "SPROUTSOCIAL_NOT_CONNECTED"
SS_UNAUTHORIZED = "SPROUTSOCIAL_UNAUTHORIZED"
SS_FORBIDDEN = "SPROUTSOCIAL_FORBIDDEN"
SS_NOT_FOUND = "SPROUTSOCIAL_NOT_FOUND"
SS_RATE_LIMITED = "SPROUTSOCIAL_RATE_LIMITED"
SS_BACKEND_ERROR = "SPROUTSOCIAL_BACKEND_ERROR"
SS_VALIDATION_FAILED = "SPROUTSOCIAL_VALIDATION_FAILED"
SS_RESPONSE_UNEXPECTED = "SPROUTSOCIAL_RESPONSE_UNEXPECTED"

_MESSAGES = {
    SS_NOT_CONNECTED: "No Sprout Social account connected. Connect one first.",
    SS_UNAUTHORIZED: "Sprout Social rejected the API token as invalid or expired.",
    SS_FORBIDDEN: "Sprout Social denied access to this resource.",
    SS_NOT_FOUND: "That Sprout Social record was not found.",
    SS_RATE_LIMITED: "Sprout Social rate-limited this request. Try again shortly.",
    SS_BACKEND_ERROR: "Sprout Social returned an error.",
    SS_VALIDATION_FAILED: "Sprout Social rejected the request as invalid.",
    SS_RESPONSE_UNEXPECTED: "Sprout Social returned an unexpected response shape.",
}


def fail(code: str, detail: str = "") -> dict:
    msg = _MESSAGES.get(code, "Sprout Social request failed.")
    if detail:
        msg = f"{msg} ({detail})"
    return {"code": code, "message": msg}


class ClientFail(Exception):
    def __init__(self, payload: dict):
        super().__init__(payload.get("message", "Sprout Social request failed."))
        self.payload = payload


def _base_url() -> str:
    return "https://api.sproutsocial.com/v1"


async def request(
    ctx, conn: dict, method: str, path: str, *,
    params: dict | None = None, json_body: Any = None, action: str = "call Sprout Social",
) -> Any:
    token = conn.get("access_token", "")
    if not token:
        raise ClientFail(fail(SS_NOT_CONNECTED))
    url = f"{_base_url()}{path}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.request(method, url, headers=headers, params=params, json=json_body)
    except httpx.HTTPError as exc:
        raise ClientFail(fail(SS_BACKEND_ERROR, f"network error while trying to {action}: {exc}")) from exc

    if resp.status_code == 401:
        raise ClientFail(fail(SS_UNAUTHORIZED))
    if resp.status_code == 403:
        raise ClientFail(fail(SS_FORBIDDEN))
    if resp.status_code == 404:
        raise ClientFail(fail(SS_NOT_FOUND))
    if resp.status_code == 429:
        raise ClientFail(fail(SS_RATE_LIMITED))
    if resp.status_code == 422 or resp.status_code == 400:
        raise ClientFail(fail(SS_VALIDATION_FAILED, resp.text[:300]))
    if resp.status_code >= 500:
        raise ClientFail(fail(SS_BACKEND_ERROR, f"HTTP {resp.status_code} while trying to {action}"))
    if resp.status_code >= 400:
        raise ClientFail(fail(SS_BACKEND_ERROR, f"HTTP {resp.status_code} while trying to {action}: {resp.text[:300]}"))

    if not resp.content:
        return {}
    try:
        return resp.json()
    except json.JSONDecodeError as exc:
        raise ClientFail(fail(SS_RESPONSE_UNEXPECTED, str(exc))) from exc
