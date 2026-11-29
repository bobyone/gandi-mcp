# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Purchase of mailbox slots (current offer)."""

from collections.abc import Mapping

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.mail.changes.slot_order import SlotOrder
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.orders.mail_order import MailOrder
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.quotes.quote_request import QuoteRequest


class SlotPurchase(MailOrder):
    """Buy slots of a mailbox type for 1 or 12 months (algorithm G.1).

    The slots belong to the organization; the domain only tells the offer. Gandi
    offers no dry run for it. The slot quota is left to Gandi, which refuses an
    order beyond it.
    """

    def __init__(
        self, services: MailServices, identity: str, domain: DomainName, order: SlotOrder
    ) -> None:
        super().__init__(services, identity, domain)
        self._order = order

    @property
    def name(self) -> str:
        return "mail.slot_purchase"

    def parameters(self) -> Mapping[str, JsonValue]:
        order = self._order
        return {
            **super().parameters(),
            "type": order.mailbox_type,
            "months": order.duration_months,
            "quantity": order.quantity,
            "autorenew": order.autorenew,
        }

    def quote_request(self, paying_organization: OrganizationId | None) -> QuoteRequest:
        order = self._order
        return MailQuoteRequest(
            order.mailbox_type, order.duration_months, order.quantity, paying_organization
        )

    def describe(self) -> LocalizedText:
        order = self._order
        message = (
            messages.PURCHASE_SLOTS_MONTH
            if order.duration_months == 1
            else messages.PURCHASE_SLOTS_YEAR
        )
        return LocalizedText(message, {"count": order.quantity, "mailbox_type": order.mailbox_type})

    async def place(self, access: GandiAccess, quote: Quote, *, dry_run: bool) -> GandiResponse:
        return await self.orders.purchase_slots(
            access, self._order, quote.request.paying_organization
        )
