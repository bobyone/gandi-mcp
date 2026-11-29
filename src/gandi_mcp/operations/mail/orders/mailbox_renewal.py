# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Renewal of a mailbox (current offer)."""

from collections.abc import Mapping

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.autorenew_change import DURATIONS
from gandi_mcp.mail.exceptions import InvalidMailInputError, MailReferenceNotFoundError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.orders.mail_order import MailOrder
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_request import QuoteRequest


class MailboxRenewal(MailOrder):
    """Renew a mailbox for 1 or 12 months (algorithm E.3), checked with a dry run.

    ``ready`` finds the address of the reference and reads the type of the
    mailbox, which the quote prices. The description names the address: it is
    only shown on the local page (ADR 22).
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        duration_months: int,
    ) -> None:
        """Raises: InvalidMailInputError for another reference or duration."""
        super().__init__(services, identity, domain)
        if reference.kind is not MailReferenceKind.MAILBOX:
            raise InvalidMailInputError("this mail reference is not a mailbox's")
        if duration_months not in DURATIONS:
            raise InvalidMailInputError("a mailbox is renewed for 1 or 12 months")
        self._reference = reference
        self._months = duration_months
        self._address: Address | None = None
        self._type: str | None = None

    @property
    def name(self) -> str:
        return "mail.mailbox_renew"

    @property
    def private_description(self) -> bool:
        return True

    @property
    def supports_dry_run(self) -> bool:
        return self.orders.renewal_dry_run

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "reference": self._reference.value, "months": self._months}

    async def ready(self, access: GandiAccess) -> None:
        address = await self._services.references.resolve(
            access, self._identity, self._domain, self._reference
        )

        async def details(gateway: MailGateway) -> str | None:
            return (await gateway.mailbox(access, address)).mailbox_type

        mailbox_type = await self._services.selector.run(access, self._domain, details)
        if mailbox_type is None:
            raise InvalidMailInputError("Gandi did not give the type of the mailbox")
        self._address, self._type = address, mailbox_type

    def quote_request(self, paying_organization: OrganizationId | None) -> QuoteRequest:
        if self._type is None:  # pragma: no cover - prepare always runs first
            raise MailReferenceNotFoundError("the mailbox was not read")
        return MailQuoteRequest(self._type, self._months, 1, paying_organization)

    def describe(self) -> LocalizedText:
        message = messages.RENEW_MAILBOX_MONTH if self._months == 1 else messages.RENEW_MAILBOX_YEAR
        address = self._address.value if self._address is not None else ""
        return LocalizedText(message, {"address": address})

    async def place(self, access: GandiAccess, quote: Quote, *, dry_run: bool) -> GandiResponse:
        if self._address is None:  # pragma: no cover - prepare always runs first
            raise MailReferenceNotFoundError("the mailbox was not read")
        return await self.orders.renew_mailbox(
            access,
            self._address,
            self._months,
            quote.request.paying_organization,
            dry_run=dry_run,
        )
