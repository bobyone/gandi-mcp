# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of listing the mailbox types with their prices (current offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.mailbox_product import MailboxProduct


class ProductCatalogCapable(ABC):
    """Only the current offer announces the prices of its mailbox types."""

    @abstractmethod
    async def products(self, access: GandiAccess) -> tuple[MailboxProduct, ...]:
        """The mailbox types that can be bought, with their prices."""
