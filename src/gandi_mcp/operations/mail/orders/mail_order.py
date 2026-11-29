# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a mail order: placed by the gateway of the current offer (ADR 21)."""

from abc import abstractmethod
from collections.abc import Mapping

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.mail.capabilities.mail_order_capable import MailOrderCapable
from gandi_mcp.mail.exceptions import LegacyOrderUnavailableError
from gandi_mcp.operations.billable_operation import BillableOperation
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class MailOrder(BillableOperation):
    """An order of the mail of a domain, run by the ``OrderExecutor`` (ADR 7).

    1. ``prepare`` (on every call, before the quote) finds the gateway of the
       offer of the domain: a legacy domain is refused, Gandi giving no price for
       its orders (``LegacyOrderUnavailableError``, ADR 21). Then :meth:`ready`
       reads what the quote and the description need.
    2. ``order`` asks the gateway to place the order (or to check it), with the
       paying organization of the quote: a mail order has no single path and body,
       so :attr:`order_path` and :meth:`order_body` are not used.
    """

    def __init__(self, services: MailServices, identity: str, domain: DomainName) -> None:
        """``identity`` is the stable identity of the account, for the mail references."""
        self._services = services
        self._identity = identity
        self._domain = domain
        self._orders: MailOrderCapable | None = None

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value}

    @property
    def order_path(self) -> tuple[str, ...]:  # pragma: no cover - placed by the gateway
        raise TypeError("a mail order is placed by the gateway of its offer")

    def order_body(self, quote: Quote) -> JsonValue:  # pragma: no cover - placed by the gateway
        raise TypeError("a mail order is placed by the gateway of its offer")

    @property
    def orders(self) -> MailOrderCapable:
        """The gateway placing the order, once prepared."""
        if self._orders is None:  # pragma: no cover - prepare always runs first
            raise LegacyOrderUnavailableError("the mail order was not prepared")
        return self._orders

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        access = GandiAccess(client, environment, token)
        gateway = await self._services.selector.gateway(access, self._domain)
        if not isinstance(gateway, MailOrderCapable):
            raise LegacyOrderUnavailableError("Gandi gives no price for legacy mail orders")
        self._orders = gateway
        await self.ready(access)

    async def ready(self, access: GandiAccess) -> None:
        """Read what the quote and the description need; nothing by default."""
        return None

    async def order(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        quote: Quote,
        *,
        dry_run: bool = False,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        access = GandiAccess(client, environment, token)
        try:
            return await self.place(access, quote, dry_run=dry_run)
        finally:
            if not dry_run:
                self._services.references.forget(self._identity, self._domain)

    @abstractmethod
    async def place(self, access: GandiAccess, quote: Quote, *, dry_run: bool) -> GandiResponse:
        """Place the order at the quoted price, or check it with ``dry_run``.

        Raises:
            GandiError: if Gandi refuses or cannot be reached.
        """
