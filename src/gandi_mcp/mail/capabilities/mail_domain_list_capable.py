# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of listing the mail domains of an account (current offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.mail_domain import MailDomain


class MailDomainListCapable(ABC):
    """The Email API lists no domain: only the current offer can list its domains."""

    @abstractmethod
    async def mail_domains(self, access: GandiAccess) -> tuple[MailDomain, ...]:
        """Every mail domain of the offer the account can manage, with free slots."""
