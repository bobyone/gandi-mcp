# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Factory of the mail reads, for one view (model or App)."""

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.reads.mail_domain_read import MailDomainRead
from gandi_mcp.operations.mail.reads.mail_domains_read import MailDomainsRead
from gandi_mcp.operations.mail.reads.mail_forwards_read import MailForwardsRead
from gandi_mcp.operations.mail.reads.mailbox_products_read import MailboxProductsRead
from gandi_mcp.operations.mail.reads.mailbox_read import MailboxRead
from gandi_mcp.operations.mail.reads.mailbox_slots_read import MailboxSlotsRead
from gandi_mcp.operations.mail.reads.mailboxes_read import MailboxesRead
from gandi_mcp.operations.mail.reads.slot_quotas_read import SlotQuotasRead


class MailReadFactory:
    """Build each mail read from tool arguments, with the identity of the account.

    The arguments are validated here (domain name, page, mail reference), so that
    the tools explain their errors like any other.
    """

    def __init__(self, accounts: AccountService, services: MailServices, view: MailView) -> None:
        self._accounts = accounts
        self._services = services
        self._view = view

    async def domains(self, account: str | None) -> MailRead:
        """The mail domains the current offer lists."""
        return MailDomainsRead(self._services, self._view, await self._identity(account))

    async def domain(self, account: str | None, domain: str) -> MailRead:
        """One mail domain."""
        name = DomainName(domain)
        return MailDomainRead(self._services, self._view, await self._identity(account), name)

    async def mailboxes(
        self, account: str | None, domain: str, page: int, per_page: int
    ) -> MailRead:
        """A page of the mailboxes of a domain."""
        name, request = DomainName(domain), PageRequest(page, per_page)
        return MailboxesRead(
            self._services, self._view, await self._identity(account), name, request
        )

    async def mailbox(self, account: str | None, domain: str, reference: str) -> MailRead:
        """One mailbox, by its mail reference."""
        name, found = DomainName(domain), MailReference(reference.strip())
        return MailboxRead(self._services, self._view, await self._identity(account), name, found)

    async def forwards(
        self, account: str | None, domain: str, page: int, per_page: int
    ) -> MailRead:
        """A page of the mail forwards of a domain."""
        name, request = DomainName(domain), PageRequest(page, per_page)
        return MailForwardsRead(
            self._services, self._view, await self._identity(account), name, request
        )

    async def slots(self, account: str | None, domain: str) -> MailRead:
        """The slots a domain can use."""
        name = DomainName(domain)
        return MailboxSlotsRead(self._services, self._view, await self._identity(account), name)

    async def products(self, account: str | None) -> MailRead:
        """The mailbox types and their prices."""
        return MailboxProductsRead(self._services, self._view, await self._identity(account))

    async def slot_quotas(self, account: str | None) -> MailRead:
        """The slot quotas of the organization."""
        return SlotQuotasRead(self._services, self._view, await self._identity(account))

    async def _identity(self, account: str | None) -> str:
        resolved = await self._accounts.resolve(
            AccountName(account) if account is not None else None
        )
        return resolved.reference.fingerprint()
