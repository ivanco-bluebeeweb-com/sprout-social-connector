"""Connection lifecycle: connect (verify + fetch customer_id via
/metadata/client), list, disconnect.

Same "secrets-store list of dicts" shape as every other BYOK connector
this session's handlers_connection.py.
"""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import sproutsocial_client as ss
from app import chat
from schemas import (
    ConnectSproutSocialParams, ConnectSproutSocialResult,
    DisconnectSproutSocialParams, DeleteResult,
    SproutSocialConnection, ConnectionList, ListConnectionsParams,
)

_CONNECTIONS_SECRET = "sproutsocial_connections"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_CONNECTIONS_SECRET)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


async def _save_connections(ctx, connections: list[dict]) -> None:
    await ctx.secrets.set(_CONNECTIONS_SECRET, json.dumps(connections))


async def resolve_connection(ctx, connection_id: str = "") -> dict | None:
    connections = await _load_connections(ctx)
    if not connections:
        return None
    if connection_id:
        return next((c for c in connections if c.get("id") == connection_id), None)
    return connections[0]


async def resolve_or_error(ctx, connection_id: str = ""):
    conn = await resolve_connection(ctx, connection_id)
    if not conn:
        return None, ActionResult.error(
            "No Sprout Social account found. Connect one with connect_sproutsocial first.",
            code=ss.SS_NOT_CONNECTED,
        )
    return conn, None


@chat.function(
    "connect_sproutsocial",
    "Connect your own Sprout Social account by saving its API token, after checking it actually works.",
    action_type="write", chain_callable=True, effects=["create:connection"], data_model=ConnectSproutSocialResult,
)
async def connect_sproutsocial(ctx, params: ConnectSproutSocialParams) -> ActionResult:
    """Verify via GET /v1/metadata/client, then save the connection with its customer_id."""
    probe_conn = {"access_token": params.access_token}
    try:
        resp = await ss.request(ctx, probe_conn, "GET", "/metadata/client", action="verify token")
    except ss.ClientFail as exc:
        return ActionResult.error(exc.payload["message"], code=exc.payload["code"])
    data = resp.get("data", []) if isinstance(resp, dict) else []
    customer_id = str(data[0].get("customer_id", "")) if data else ""
    connections = await _load_connections(ctx)
    conn_id = str(uuid.uuid4())
    connections.append({
        "id": conn_id,
        "label": params.label or "Sprout Social account",
        "access_token": params.access_token,
        "customer_id": customer_id,
    })
    await _save_connections(ctx, connections)
    return ActionResult.success(ConnectSproutSocialResult(
        connection_id=conn_id, label=params.label or "Sprout Social account", customer_id=customer_id,
    ), summary="Sproutsocial connected.")


@chat.function(
    "disconnect_sproutsocial",
    "Disconnect a Sprout Social account: deletes the saved API token. Nothing in Sprout Social itself is changed.",
    action_type="write", chain_callable=True, effects=["delete:connection"], data_model=DeleteResult,
)
async def disconnect_sproutsocial(ctx, params: DisconnectSproutSocialParams) -> ActionResult:
    connections = await _load_connections(ctx)
    remaining = [c for c in connections if c.get("id") != params.connection_id]
    if len(remaining) == len(connections):
        return ActionResult.error("Connection not found.", code=ss.SS_NOT_FOUND)
    await _save_connections(ctx, remaining)
    return ActionResult.success(DeleteResult(deleted=True, id=params.connection_id), summary="Sproutsocial disconnected.")


@chat.function(
    "list_connections",
    "List the connected Sprout Social accounts.",
    action_type="read", chain_callable=True, data_model=ConnectionList,
)
async def list_connections(ctx, params: ListConnectionsParams) -> ActionResult:
    connections = await _load_connections(ctx)
    return ActionResult.success(ConnectionList(connections=[
        SproutSocialConnection(id=c.get("id", ""), label=c.get("label", ""), customer_id=c.get("customer_id", ""))
        for c in connections
    ]), summary="Connections listed.")
