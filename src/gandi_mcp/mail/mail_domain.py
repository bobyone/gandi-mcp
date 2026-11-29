# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Entity of a mail domain."""

from dataclasses import dataclass

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.mail.dns_state import DnsState
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_settings import MailSettings


@dataclass(frozen=True)
class MailDomain:
    """A domain whose mail is hosted by Gandi, registered at Gandi or elsewhere.

    Attributes:
        name: The domain.
        offer: Its mail offer; all its mailboxes belong to it.
        free_slots: Free slots it can use, when Gandi gives the count (current offer).
        dns: Its DNS validation state (current offer, details only).
        settings: Its mail settings (legacy offer, details only).
    """

    name: DomainName
    offer: MailOffer
    free_slots: int | None = None
    dns: DnsState | None = None
    settings: MailSettings | None = None
