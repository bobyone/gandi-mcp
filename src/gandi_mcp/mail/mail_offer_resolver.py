# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the detection of the mail offer of a domain."""

from abc import ABC, abstractmethod

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.mail_offer import MailOffer


class MailOfferResolver(ABC):
    """Tell which mail offer hosts the mailboxes of a domain (algorithm A)."""

    @abstractmethod
    async def offer(self, access: GandiAccess, domain: DomainName) -> MailOffer:
        """The offer of the domain.

        Raises:
            MailDomainNotFoundError: if the domain has no Gandi mail.
            GandiError: if Gandi refuses or cannot be reached.
        """

    @abstractmethod
    def forget(self, access: GandiAccess, domain: DomainName) -> None:
        """Drop what is known of the domain, so that the next call detects again."""
