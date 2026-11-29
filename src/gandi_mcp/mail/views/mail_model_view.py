# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Presentation of mail entities to the model: no address, no message (ADR 20)."""

from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.views.mail_view import MailView


class MailModelView(MailView):
    """An allow-list of fields: the mail reference stands for the address.

    Aliases, forward destinations and the responder message are reduced to counts
    or to whether they are set.
    """

    def mailbox(self, mailbox: Mailbox, reference: MailReference) -> JsonValue:
        return self.mailbox_fields(mailbox, reference)

    def forward(self, forward: MailForward, reference: MailReference) -> JsonValue:
        return {
            "reference": reference.value,
            "domain": forward.source.domain.unicode,
            "destination_count": len(forward.destinations),
        }
