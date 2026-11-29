# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Factory of the mail writes and orders, from tool arguments."""

from collections.abc import Sequence

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.capabilities.dns_validation_capable import DNS_RECORDS
from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.changes.responder_change import moment
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.operations.billable_operation import BillableOperation
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.orders.mailbox_renewal import MailboxRenewal
from gandi_mcp.operations.mail.orders.slot_purchase import SlotPurchase
from gandi_mcp.operations.mail.writes.dns_validation import DnsValidation
from gandi_mcp.operations.mail.writes.mail_forward_change import MailForwardChange
from gandi_mcp.operations.mail.writes.mail_forward_creation import MailForwardCreation
from gandi_mcp.operations.mail.writes.mail_forward_deletion import MailForwardDeletion
from gandi_mcp.operations.mail.writes.mail_settings_change import MailSettingsChange
from gandi_mcp.operations.mail.writes.mailbox_aliases_change import MailboxAliasesChange
from gandi_mcp.operations.mail.writes.mailbox_autorenew_change import MailboxAutorenewChange
from gandi_mcp.operations.mail.writes.mailbox_creation import MailboxCreation
from gandi_mcp.operations.mail.writes.mailbox_deletion import MailboxDeletion
from gandi_mcp.operations.mail.writes.mailbox_password_change import MailboxPasswordChange
from gandi_mcp.operations.mail.writes.mailbox_purge import MailboxPurge
from gandi_mcp.operations.mail.writes.mailbox_responder_change import MailboxResponderChange
from gandi_mcp.operations.mail.writes.slot_refund import SlotRefund
from gandi_mcp.operations.operation import Operation
from gandi_mcp.secrets.secret_value import SecretValue


def _lines(values: Sequence[str]) -> tuple[str, ...]:
    return tuple(item.strip() for item in values if item.strip())


class MailWriteFactory:
    """Build each mail write or order from tool arguments, with the account identity.

    The arguments are validated here (domain name, mail reference, durations,
    dates), so that the tools explain their errors like any other. The ``*_given``
    builders serve the App, which gives the private values itself (ADR 20).
    """

    def __init__(self, accounts: AccountService, services: MailServices) -> None:
        self._accounts = accounts
        self._services = services

    async def mailbox_create(
        self, account: str | None, domain: str, mailbox_type: str, duration_months: int
    ) -> Operation:
        """A mailbox whose address and password are typed on the confirmation page."""
        return MailboxCreation(
            self._services,
            await self._identity(account),
            DomainName(domain),
            mailbox_type,
            duration_months=duration_months,
        )

    async def mailbox_create_given(
        self,
        account: str | None,
        domain: str,
        *,
        mailbox_type: str,
        duration_months: int,
        local_part: str,
        password: str,
        aliases: Sequence[str],
    ) -> Operation:
        """A mailbox whose address and password the App gives."""
        name = DomainName(domain)
        preset = NewMailbox(
            Address(local_part.strip(), name),
            mailbox_type,
            SecretValue(password),
            _lines(aliases),
            duration_months,
        )
        return MailboxCreation(
            self._services,
            await self._identity(account),
            name,
            mailbox_type,
            duration_months=duration_months,
            preset=preset,
        )

    async def mailbox_aliases(
        self, account: str | None, domain: str, mailbox: str, aliases: Sequence[str] | None = None
    ) -> Operation:
        """The aliases of a mailbox: typed on the confirmation page, or given by the App."""
        return MailboxAliasesChange(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
            _lines(aliases) if aliases is not None else None,
        )

    async def mailbox_responder(
        self,
        account: str | None,
        domain: str,
        mailbox: str,
        *,
        activated: bool,
        starts_at: str | None,
        ends_at: str | None,
        message: str | None = None,
    ) -> Operation:
        """The responder of a mailbox; its message typed on the confirmation page
        unless the App gives it."""
        return MailboxResponderChange(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
            activated=activated,
            starts_at=moment(starts_at),
            ends_at=moment(ends_at),
            message=message,
        )

    async def mailbox_autorenew(
        self,
        account: str | None,
        domain: str,
        mailbox: str,
        activated: bool,
        duration_months: int | None,
    ) -> Operation:
        """The automatic renewal of a mailbox."""
        return MailboxAutorenewChange(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
            AutorenewChange(activated, duration_months),
        )

    async def mailbox_password(
        self, account: str | None, domain: str, mailbox: str, password: str | None = None
    ) -> Operation:
        """The password of a mailbox: typed on the confirmation page, or given by the App."""
        return MailboxPasswordChange(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
            SecretValue(password) if password is not None else None,
        )

    async def mailbox_delete(self, account: str | None, domain: str, mailbox: str) -> Operation:
        """The deletion of a mailbox."""
        return MailboxDeletion(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
        )

    async def mailbox_purge(self, account: str | None, domain: str, mailbox: str) -> Operation:
        """The purge of a mailbox (legacy offer)."""
        return MailboxPurge(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
        )

    async def forward_create(self, account: str | None, domain: str) -> Operation:
        """A mail forward whose source and destinations are typed on the confirmation page."""
        return MailForwardCreation(
            self._services, await self._identity(account), DomainName(domain)
        )

    async def forward_create_given(
        self, account: str | None, domain: str, source: str, destinations: Sequence[str]
    ) -> Operation:
        """A mail forward whose source and destinations the App gives."""
        name = DomainName(domain)
        preset = MailForward(Address(source.strip(), name), _lines(destinations))
        return MailForwardCreation(self._services, await self._identity(account), name, preset)

    async def forward_update(
        self,
        account: str | None,
        domain: str,
        forward: str,
        destinations: Sequence[str] | None = None,
    ) -> Operation:
        """The destinations of a mail forward: typed on the confirmation page, or given
        by the App."""
        return MailForwardChange(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(forward.strip()),
            _lines(destinations) if destinations is not None else None,
        )

    async def forward_delete(self, account: str | None, domain: str, forward: str) -> Operation:
        """The deletion of a mail forward."""
        return MailForwardDeletion(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(forward.strip()),
        )

    async def slot_refund(self, account: str | None, domain: str, slot: str) -> Operation:
        """The refund of a free slot (legacy offer)."""
        return SlotRefund(self._services, await self._identity(account), DomainName(domain), slot)

    async def dns_validate(
        self, account: str | None, domain: str, records: Sequence[str] | None
    ) -> Operation:
        """The check of the mail records of a zone (current offer)."""
        return DnsValidation(
            self._services,
            await self._identity(account),
            DomainName(domain),
            tuple(records) if records else DNS_RECORDS,
        )

    async def settings(
        self, account: str | None, domain: str, antispam: str | None, dkim: str | None
    ) -> Operation:
        """The antispam and DKIM settings of a domain (legacy offer)."""
        return MailSettingsChange(
            self._services, await self._identity(account), DomainName(domain), antispam, dkim
        )

    async def mailbox_renew(
        self, account: str | None, domain: str, mailbox: str, duration_months: int
    ) -> BillableOperation:
        """The renewal of a mailbox (current offer)."""
        return MailboxRenewal(
            self._services,
            await self._identity(account),
            DomainName(domain),
            MailReference(mailbox.strip()),
            duration_months,
        )

    async def slot_purchase(
        self,
        account: str | None,
        domain: str,
        *,
        mailbox_type: str,
        duration_months: int,
        quantity: int,
        autorenew: bool,
    ) -> BillableOperation:
        """The purchase of slots (current offer)."""
        order = SlotOrder(mailbox_type.strip(), duration_months, quantity, autorenew)
        return SlotPurchase(
            self._services, await self._identity(account), DomainName(domain), order
        )

    async def _identity(self, account: str | None) -> str:
        resolved = await self._accounts.resolve(
            AccountName(account) if account is not None else None
        )
        return resolved.reference.fingerprint()
