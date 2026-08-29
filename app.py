"""Extension declaration, secrets, lifecycle hooks.

WHY BYOK, same reasoning as every other connector this session -- the
user's own Sprout Social account (publishing, messages, profiles,
analytics) is managed via their own API token.

WHY A STATIC API TOKEN (no OAuth2 client_id/secret flow implemented
here), CONFIRMED against api.sproutsocial.com/docs and
support.sproutsocial.com, 2026-08-29: Sprout Social's Public API v1
supports both a JWT/OAuth2 flow AND a simpler long-lived account-scoped
"Sprout API Token" generated directly in Account Settings > Global
Features > API > API Token Management -- sent as
`Authorization: Bearer {token}` on every request to
https://api.sproutsocial.com/v1. This matches the same "paste your own
long-lived token" pattern as Klaviyo/HubSpot Private App tokens in this
portfolio -- no client_id/secret/refresh cycle to manage.

WHY EACH CONNECTION ALSO STORES customer_id: Sprout Social's API is
customer_id-scoped (from GET /v1/metadata/client) -- every subsequent
call is made under /v1/{customer_id}/....

WHY EACH CONNECTION STORES access_token + customer_id, SAME SHAPE AS
EVERY OTHER STATIC-TOKEN CONNECTOR THIS SESSION.
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "sprout-social-connector",
    version="0.1.0",
    display_name="Sprout Social",
    icon="icon.svg",
    capabilities=["sproutsocial:read", "sproutsocial:write"],
    description=(
        "Connect your own Sprout Social account (API token) to manage "
        "social profiles, publishing, messages, and analytics."
    ),
)

chat = ChatExtension(ext)
