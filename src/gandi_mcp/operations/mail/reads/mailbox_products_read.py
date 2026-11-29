# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of the mailbox types and their prices (current offer)."""

from collections.abc import Mapping

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.capabilities.product_catalog_capable import ProductCatalogCapable
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.operations.mail.mail_read import MailRead


class MailboxProductsRead(MailRead):
    """The mailbox types that can be bought, with their prices per unit of duration."""

    @property
    def name(self) -> str:
        return "mail.products"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        selector = self._services.selector
        catalog = selector.capability(selector.for_offer(MailOffer.CURRENT), ProductCatalogCapable)
        products = await catalog.products(access)
        return [self._view.product(product) for product in products], len(products)
