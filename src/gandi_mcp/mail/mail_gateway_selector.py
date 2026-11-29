# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Choice of the gateway of the mail offer of a domain (strategy)."""

import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import cast

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.exceptions import GandiNotFoundError, GandiValidationError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.exceptions import OfferOperationUnavailableError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_offer_resolver import MailOfferResolver

logger = logging.getLogger(__name__)


class MailGatewaySelector:
    """Give the gateway of the offer of a domain, or one of its capabilities.

    A call that Gandi refuses as unknown or not manageable with this API (the
    domain may have moved to the other offer) triggers one new detection; the call
    is made again only when the offer changed.
    """

    def __init__(self, resolver: MailOfferResolver, gateways: Sequence[MailGateway]) -> None:
        """One gateway per offer."""
        self._resolver = resolver
        self._gateways = {gateway.offer: gateway for gateway in gateways}

    def for_offer(self, offer: MailOffer) -> MailGateway:
        """The gateway of an offer."""
        return self._gateways[offer]

    async def gateway(self, access: GandiAccess, domain: DomainName) -> MailGateway:
        """The gateway of the offer of the domain.

        Raises:
            MailDomainNotFoundError: if the domain has no Gandi mail.
        """
        return self.for_offer(await self._resolver.offer(access, domain))

    def capability[C](self, gateway: MailGateway, kind: Callable[..., C]) -> C:
        """The gateway as ``kind``, a capability class (abstract classes accepted).

        Raises:
            OfferOperationUnavailableError: if its offer does not provide it.
        """
        capability = cast("type[C]", kind)
        if not isinstance(gateway, capability):
            raise OfferOperationUnavailableError(
                f"the {gateway.offer.value} mail offer has no {capability.__name__}"
            )
        return gateway

    async def run[T](
        self,
        access: GandiAccess,
        domain: DomainName,
        action: Callable[[MailGateway], Awaitable[T]],
    ) -> T:
        """Run ``action`` on the gateway of the domain, detecting the offer again once.

        Raises:
            MailDomainNotFoundError, OfferOperationUnavailableError, GandiError.
        """
        gateway = await self.gateway(access, domain)
        try:
            return await action(gateway)
        except (GandiNotFoundError, GandiValidationError):
            self._resolver.forget(access, domain)
            again = await self.gateway(access, domain)
            if again is gateway:
                raise
            logger.info("mail offer changed to %s", again.offer.value)
            return await action(again)
