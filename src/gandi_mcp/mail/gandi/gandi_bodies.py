# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Bodies of the Gandi mail writes, shared by the two mail APIs."""

from datetime import UTC, datetime

from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.responder_change import ResponderChange


def gandi_date(moment: datetime) -> str:
    """A date as Gandi reads it: UTC, ISO 8601, to the second."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def responder_body(responder: ResponderChange, flag: str) -> dict[str, JsonValue]:
    """The responder object; ``flag`` names its on/off field in the API."""
    body: dict[str, JsonValue] = {flag: responder.activated}
    if responder.message is not None:
        body["message"] = responder.message
    if responder.starts_at is not None:
        body["starts_at"] = gandi_date(responder.starts_at)
    if responder.ends_at is not None:
        body["ends_at"] = gandi_date(responder.ends_at)
    return body


def change_body(change: MailboxChange, responder_flag: str) -> dict[str, JsonValue]:
    """The ``PATCH`` body of a mailbox change: only the parts that change."""
    body: dict[str, JsonValue] = {}
    if change.aliases is not None:
        body["aliases"] = list(change.aliases)
    if change.responder is not None:
        body["responder"] = responder_body(change.responder, responder_flag)
    if change.autorenew is not None:
        # Both APIs write it ``activated`` (even the Email API, which reads it ``enabled``).
        body["autorenew"] = {
            "activated": change.autorenew.activated,
            "duration": change.autorenew.duration,
        }
    if change.password is not None:
        body["password"] = change.password.reveal()
    return body
