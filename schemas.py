"""Pydantic param/result models for Sprout Social Connector.

Same "explicit ConnectionScoped mixin + one params + one result class per
@chat.function" shape as every other connector this session's schemas.py.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class ConnectionScoped(BaseModel):
    connection_id: str = Field("", description="Which saved Sprout Social account to use. Omit if only one is connected.")


# ── Connection lifecycle ────────────────────────────────────────────────

class ConnectSproutSocialParams(BaseModel):
    label: str = Field("", description="A friendly name for this account, e.g. 'Marketing team'.")
    access_token: str = Field(description="Your Sprout Social API token (Account Settings > API Token Management).")


class ConnectSproutSocialResult(BaseModel):
    connection_id: str = ""
    label: str = ""
    customer_id: str = ""


class DisconnectSproutSocialParams(BaseModel):
    connection_id: str = Field(description="The connection id to disconnect, from list_connections.")


class DeleteResult(BaseModel):
    deleted: bool = False
    id: str = ""


class SproutSocialConnection(BaseModel):
    id: str = ""
    label: str = ""
    customer_id: str = ""


class ConnectionList(BaseModel):
    connections: list[SproutSocialConnection] = Field(default_factory=list)


class ListConnectionsParams(BaseModel):
    pass


# ── Profiles ─────────────────────────────────────────────────────────────

class ListProfilesParams(ConnectionScoped):
    pass


class Profile(BaseModel):
    customer_profile_id: int = 0
    network_type: str = ""
    name: str = ""
    native_name: str = ""
    link: str = ""


class ProfileList(BaseModel):
    profiles: list[Profile] = Field(default_factory=list)


# ── Messages / publishing ───────────────────────────────────────────────

class ListMessagesParams(ConnectionScoped):
    customer_profile_ids: list[int] = Field(default_factory=list, description="Profile ids to fetch messages for.")


class Message(BaseModel):
    id: str = ""
    text: str = ""
    created_time: str = ""
    perma_link: str = ""


class MessageList(BaseModel):
    messages: list[Message] = Field(default_factory=list)


class CreateOutgoingMessageParams(ConnectionScoped):
    customer_profile_ids: list[int] = Field(description="Which connected social profiles to publish to.")
    text: str = Field(description="The post text/caption to publish.")
    scheduled_send_time: str = Field("", description="ISO 8601 datetime to schedule the post for. Omit to send now.")


class OutgoingMessageResult(BaseModel):
    id: str = ""
    status: str = ""


class DeleteOutgoingMessageParams(ConnectionScoped):
    message_id: str = Field(description="The scheduled/queued outgoing message id to cancel.")


# ── Tags ─────────────────────────────────────────────────────────────────

class ListTagsParams(ConnectionScoped):
    pass


class Tag(BaseModel):
    tag_id: int = 0
    text: str = ""
    color: str = ""


class TagList(BaseModel):
    tags: list[Tag] = Field(default_factory=list)


class CreateTagParams(ConnectionScoped):
    text: str = Field(description="The tag's display name.")
    color: str = Field("", description="Hex color for the tag, e.g. '#FF5733'.")


class TagCreateResult(BaseModel):
    tag_id: int = 0
    text: str = ""


# ── Analytics ────────────────────────────────────────────────────────────

class GetProfileAnalyticsParams(ConnectionScoped):
    customer_profile_ids: list[int] = Field(description="Which profiles to pull analytics for.")
    metrics: list[str] = Field(default_factory=lambda: ["impressions", "engagements", "followers_count"], description="Which metrics to fetch.")
    date_from: str = Field(description="Start date, YYYY-MM-DD.")
    date_to: str = Field(description="End date, YYYY-MM-DD.")


class AnalyticsRow(BaseModel):
    customer_profile_id: int = 0
    metric_values: dict = Field(default_factory=dict)


class AnalyticsReport(BaseModel):
    rows: list[AnalyticsRow] = Field(default_factory=list)


# ── Value-add report ─────────────────────────────────────────────────────

class AuditSproutSocialAccountParams(ConnectionScoped):
    pass


class SproutSocialAccountReport(BaseModel):
    total_profiles: int = 0
    profiles_by_network: dict = Field(default_factory=dict)
    total_tags: int = 0
