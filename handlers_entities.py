"""Profiles, Messages/publishing, Tags, Analytics for Sprout Social
Connector.

Confirmed against api.sproutsocial.com/docs, 2026-08-29:
GET /{customer_id}/metadata/customer/profiles,
GET /{customer_id}/messages, POST /{customer_id}/publishing,
DELETE /{customer_id}/publishing/{id},
GET/POST /{customer_id}/metadata/tags,
POST /{customer_id}/analytics/profiles.
"""
from __future__ import annotations

from imperal_sdk import ActionResult

import sproutsocial_client as ss
from app import chat
from handlers_connection import resolve_or_error
from schemas import (
    ListProfilesParams, ProfileList, Profile,
    ListMessagesParams, MessageList, Message,
    CreateOutgoingMessageParams, OutgoingMessageResult,
    DeleteOutgoingMessageParams, DeleteResult,
    ListTagsParams, TagList, Tag,
    CreateTagParams, TagCreateResult,
    GetProfileAnalyticsParams, AnalyticsReport, AnalyticsRow,
)


def _profile_entity(p: dict) -> Profile:
    return Profile(
        customer_profile_id=p.get("customer_profile_id", 0),
        network_type=p.get("network_type", ""), name=p.get("name", ""),
        native_name=p.get("native_name", ""), link=p.get("link", ""),
    )


@chat.function(
    "list_profiles",
    "List connected social profiles (Facebook, Instagram, Twitter/X, LinkedIn, etc.) on the connected Sprout Social account.",
    action_type="read", chain_callable=True, data_model=ProfileList,
)
async def list_profiles(ctx, params: ListProfilesParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        resp = await ss.request(ctx, conn, "GET", f"/{conn['customer_id']}/metadata/customer/profiles", action="list profiles")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = resp.get("data", []) if isinstance(resp, dict) else []
    return ActionResult.success(ProfileList(profiles=[_profile_entity(p) for p in data]), summary="Profiles listed.")


@chat.function(
    "list_messages",
    "List received/published messages for one or more connected social profiles.",
    action_type="read", chain_callable=True, data_model=MessageList,
)
async def list_messages(ctx, params: ListMessagesParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    body = {"filters": [f"customer_profile_id.eq({','.join(str(i) for i in params.customer_profile_ids)})"]} if params.customer_profile_ids else {}
    try:
        resp = await ss.request(ctx, conn, "POST", f"/{conn['customer_id']}/messages", json_body=body, action="list messages")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = resp.get("data", []) if isinstance(resp, dict) else []
    return ActionResult.success(MessageList(messages=[
        Message(id=str(m.get("message_id", "")), text=m.get("text", ""),
                created_time=m.get("created_time", ""), perma_link=m.get("perma_link", ""))
        for m in data
    ]), summary="Messages listed.")


@chat.function(
    "create_outgoing_message",
    "Publish (or schedule) a new post to one or more connected social profiles.",
    action_type="write", chain_callable=True, effects=["create:message"], data_model=OutgoingMessageResult,
)
async def create_outgoing_message(ctx, params: CreateOutgoingMessageParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    body = {
        "customer_profile_ids": params.customer_profile_ids,
        "text": params.text,
    }
    if params.scheduled_send_time:
        body["scheduled_send_time"] = params.scheduled_send_time
    try:
        m = await ss.request(ctx, conn, "POST", f"/{conn['customer_id']}/publishing", json_body=body, action="create outgoing message")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = m.get("data", {}) if isinstance(m, dict) else {}
    return ActionResult.success(OutgoingMessageResult(id=str(data.get("outgoing_message_id", "")), status=data.get("status", "")), summary="Outgoing message created.")


@chat.function(
    "delete_outgoing_message",
    "Cancel a scheduled/queued outgoing message before it's sent.",
    action_type="write", chain_callable=True, effects=["delete:message"], data_model=DeleteResult,
)
async def delete_outgoing_message(ctx, params: DeleteOutgoingMessageParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        await ss.request(ctx, conn, "DELETE", f"/{conn['customer_id']}/publishing/{params.message_id}", action="delete outgoing message")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    return ActionResult.success(DeleteResult(deleted=True, id=params.message_id), summary="Outgoing message deleted.")


@chat.function(
    "list_tags",
    "List tags configured on this Sprout Social account (organizing labels attachable to messages/campaigns).",
    action_type="read", chain_callable=True, data_model=TagList,
)
async def list_tags(ctx, params: ListTagsParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        resp = await ss.request(ctx, conn, "GET", f"/{conn['customer_id']}/metadata/tags", action="list tags")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = resp.get("data", []) if isinstance(resp, dict) else []
    return ActionResult.success(TagList(tags=[
        Tag(tag_id=t.get("tag_id", 0), text=t.get("text", ""), color=t.get("color", "")) for t in data
    ]), summary="Tags listed.")


@chat.function(
    "create_tag",
    "Create a new tag on this Sprout Social account.",
    action_type="write", chain_callable=True, effects=["create:tag"], data_model=TagCreateResult,
)
async def create_tag(ctx, params: CreateTagParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    body = {"text": params.text}
    if params.color:
        body["color"] = params.color
    try:
        t = await ss.request(ctx, conn, "POST", f"/{conn['customer_id']}/metadata/tags", json_body=body, action="create tag")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = t.get("data", {}) if isinstance(t, dict) else {}
    return ActionResult.success(TagCreateResult(tag_id=data.get("tag_id", 0), text=data.get("text", params.text)), summary="Tag created.")


@chat.function(
    "get_profile_analytics",
    "Read analytics metrics (impressions, engagements, followers, etc.) for one or more connected social profiles over a date range.",
    action_type="read", chain_callable=True, data_model=AnalyticsReport,
)
async def get_profile_analytics(ctx, params: GetProfileAnalyticsParams) -> ActionResult:
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    body = {
        "filters": [f"customer_profile_id.eq({','.join(str(i) for i in params.customer_profile_ids)})",
                    f"reporting_period.in({params.date_from}...{params.date_to})"],
        "metrics": params.metrics,
    }
    try:
        resp = await ss.request(ctx, conn, "POST", f"/{conn['customer_id']}/analytics/profiles", json_body=body, action="get profile analytics")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = resp.get("data", []) if isinstance(resp, dict) else []
    rows = [
        AnalyticsRow(customer_profile_id=(r.get("dimensions", {}) or {}).get("customer_profile_id", 0),
                     metric_values=r.get("metrics", {}))
        for r in data
    ]
    return ActionResult.success(AnalyticsReport(rows=rows), summary="Profile analytics retrieved.")
