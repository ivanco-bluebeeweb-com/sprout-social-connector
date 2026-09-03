"""Panel UI -- connections list/connect form + the one required "App
settings" entry point. Uses slot="left" (SDK valid slots are
['bottom','center','chat-sidebar','left','overlay','right']) and the
corrected Form/Input kwargs (ui.Form(submit_label=...),
ui.Text(variant="label") for each Input).

SIDEBAR CONTENT -- NO CARDS ANYWHERE, per ~/UI_INTERFACE_STANDARD.md's
"left sidebar, no decorated cards" rule. Disconnect lives only in the
"App settings" screen (panels_settings.py). The one secondary "App
settings" button is always the LAST element at the bottom of the sidebar.

PER ~/UI_INTERFACE_STANDARD.md (2026-08-21 addendum): every Input carries
its own visible label, the placeholder text is always contextually
specific, the form's own container is stretched to the full width of the
left sidebar, and the form's inner content is stretched to fill that
container. The "How do I set this up?" instructions live ONLY in the help
modal below -- never duplicated as static sidebar text.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers_connection as h


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", icon="settings", on_click=ui.Call("__panel__sproutsocial_settings"),
    )


def _connection_row(c: dict) -> ui.UINode:
    label = c.get("label") or "Sprout Social account"
    return ui.Stack(direction="v", gap=1, children=[
        ui.Text(label, variant="body"),
        ui.Text(c.get("customer_id", ""), variant="caption"),
    ])


def _connections_section(connections: list[dict]) -> ui.UINode:
    if not connections:
        return ui.Text("No Sprout Social accounts connected yet.", variant="caption")
    children: list[ui.UINode] = []
    for i, c in enumerate(connections):
        if i > 0:
            children.append(ui.Divider())
        children.append(_connection_row(c))
    return ui.Stack(direction="v", gap=2, children=children)


def _help_modal() -> ui.UINode:
    return ui.Modal(
        trigger=ui.Button("How do I set this up?", variant="link", size="sm"),
        title="Connecting Sprout Social",
        children=[
            ui.Stack(direction="v", gap=2, children=[
                ui.Text("1. Log in to Sprout Social and go to Account Settings.", variant="body"),
                ui.Text("2. Under Global Features, open API > API Token Management.", variant="body"),
                ui.Text("3. Generate a new API token and copy it.", variant="body"),
                ui.Text("4. Paste it below along with a friendly label.", variant="body"),
            ]),
        ],
    )


def _connect_form() -> ui.UINode:
    return ui.Stack(direction="v", gap=2, children=[
        ui.Button("Connect Sprout Social (OAuth 2.0)", variant="primary", size="sm", icon="login"),
        ui.Divider(),
        ui.Text("Or connect via API Token", variant="caption"),
        ui.Form(
            submit_label="Connect Sprout Social (Token)",
            action=ui.Call("connect_sproutsocial"),
            children=[
            ui.Stack(direction="v", gap=3, children=[
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("Account label", variant="label"),
                    ui.Input(param_name="label", placeholder="e.g. Marketing team"),
                ]),
                ui.Stack(direction="v", gap=1, children=[
                    ui.Text("API token", variant="label"),
                    ui.Input(param_name="access_token", placeholder="Paste your Sprout Social API token"),
                ]),
            ]),
        ],
    )
    ])


@ext.panel("sproutsocial_sidebar", slot="left")
async def sproutsocial_sidebar(ctx, **kwargs) -> object:
    connections = await h._load_connections(ctx)
    return ui.Stack(direction="v", gap=3, children=[
        ui.Text("Sprout Social", variant="heading"),
        _connections_section(connections),
        ui.Divider(),
        ui.Stack(direction="v", gap=2, children=[
            _connect_form(),
            _help_modal(),
        ]),
        ui.Spacer(),
        _settings_button(),
    ])
