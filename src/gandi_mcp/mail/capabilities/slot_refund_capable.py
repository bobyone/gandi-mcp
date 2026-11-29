# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of refunding a free slot (legacy offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess


class SlotRefundCapable(ABC):
    """Only the legacy offer gives back a free, refundable slot for a refund."""

    @abstractmethod
    async def refund_slot(self, access: GandiAccess, domain: DomainName, slot_id: str) -> None:
        """Give back a free slot of the domain; the unused time is refunded.

        Raises:
            SlotNotRefundableError: if the slot is used, unknown or not refundable.
        """
