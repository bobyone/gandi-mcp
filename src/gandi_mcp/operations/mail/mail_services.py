# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Parameter object of what every mail operation uses."""

from dataclasses import dataclass

from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_reference_codec import MailReferenceCodec
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver


@dataclass(frozen=True)
class MailServices:
    """The gateways of the offers, the mail references and their resolution.

    Attributes:
        selector: Gives the gateway of the offer of a domain.
        codec: Computes the mail reference of an address.
        references: Finds the address a mail reference designates.
    """

    selector: MailGatewaySelector
    codec: MailReferenceCodec
    references: MailReferenceResolver
