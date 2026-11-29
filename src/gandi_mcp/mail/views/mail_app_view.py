# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Presentation of mail entities to the MCP App: addresses and messages included."""

from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.views.mail_view import MailView, known


class MailAppView(MailView):
    """Everything the model view shows, and the personal data the screen needs.

    Only the app-only tools use it: a result of a call made by the App never
    reaches the model (ADR 12).
    """

    def mailbox(self, mailbox: Mailbox, reference: MailReference) -> JsonValue:
        fields = self.mailbox_fields(mailbox, reference)
        fields["address"] = mailbox.address.value
        if mailbox.aliases is not None:
            fields["aliases"] = list(mailbox.aliases)
        if mailbox.responder is not None and mailbox.responder.message is not None:
            responder = fields.get("responder")
            if isinstance(responder, dict):
                responder["message"] = mailbox.responder.message
        return known(fields)

    def forward(self, forward: MailForward, reference: MailReference) -> JsonValue:
        return {
            "reference": reference.value,
            "domain": forward.source.domain.unicode,
            "source": forward.source.value,
            "destinations": list(forward.destinations),
            "destination_count": len(forward.destinations),
        }
