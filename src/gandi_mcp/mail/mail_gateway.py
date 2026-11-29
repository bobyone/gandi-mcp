# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of the access to one Gandi mail offer (adapter)."""

from abc import ABC, abstractmethod

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.mail_domain import MailDomain
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_page import MailPage
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.mailbox_slot import MailboxSlot


class MailGateway(ABC):
    """The operations both mail offers provide, on core entities (ADR 19).

    What only one offer provides is a separate capability (``mail.capabilities``),
    implemented by that offer's gateway only. Every method raises ``GandiError`` when
    Gandi refuses or cannot be reached, ``GandiNotFoundError`` for an unknown
    resource. Gandi data is untrusted: an item Gandi describes badly is skipped.
    """

    @property
    @abstractmethod
    def offer(self) -> MailOffer:
        """The mail offer this gateway reaches."""

    @abstractmethod
    async def domain(self, access: GandiAccess, domain: DomainName) -> MailDomain:
        """The details of a mail domain of this offer."""

    @abstractmethod
    async def mailboxes(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[Mailbox]:
        """A page of the mailboxes of a domain, sorted by address."""

    @abstractmethod
    async def mailbox(self, access: GandiAccess, address: Address) -> Mailbox:
        """The details of a mailbox, with its aliases and responder."""

    @abstractmethod
    async def forwards(
        self, access: GandiAccess, domain: DomainName, page: PageRequest
    ) -> MailPage[MailForward]:
        """A page of the mail forwards of a domain, sorted by source."""

    @abstractmethod
    async def slots(self, access: GandiAccess, domain: DomainName) -> tuple[MailboxSlot, ...]:
        """The slots usable by the domain: its own (legacy offer) or the
        organization's (current offer)."""
