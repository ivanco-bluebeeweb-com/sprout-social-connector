"""Value-add reports for Sprout Social Connector -- account profile
overview, same "aggregate raw records into one glance" shape as every
other connector's handlers_reports.py this session.
"""
from __future__ import annotations

from imperal_sdk import ActionResult

import sproutsocial_client as ss
from app import chat
from handlers_connection import resolve_or_error
from schemas import (
    AuditSproutSocialAccountParams, SproutSocialAccountReport,
)


@chat.function(
    "audit_sproutsocial_account",
    "Build one aggregated account overview for the connected Sprout Social account: total connected "
    "profiles broken down by network, and total configured tags.",
    action_type="read", chain_callable=True, data_model=SproutSocialAccountReport,
)
async def audit_sproutsocial_account(ctx, params: AuditSproutSocialAccountParams) -> ActionResult:
    """Scan /metadata/customer/profiles and /metadata/tags and summarize."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        profiles_resp = await ss.request(ctx, conn, "GET", f"/{conn['customer_id']}/metadata/customer/profiles", action="list profiles for audit")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    profiles = profiles_resp.get("data", []) if isinstance(profiles_resp, dict) else []
    by_network: dict = {}
    for p in profiles:
        net = p.get("network_type", "unknown")
        by_network[net] = by_network.get(net, 0) + 1
    total_tags = 0
    try:
        tags_resp = await ss.request(ctx, conn, "GET", f"/{conn['customer_id']}/metadata/tags", action="list tags for audit")
        tags = tags_resp.get("data", []) if isinstance(tags_resp, dict) else []
        total_tags = len(tags)
    except ss.ClientFail:
        pass
    return ActionResult.success(SproutSocialAccountReport(
        total_profiles=len(profiles),
        profiles_by_network=by_network,
        total_tags=total_tags,
    ), summary="Sproutsocial account audit ready.")
