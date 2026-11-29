# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of reading the slot quotas of the organization (current offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.slot_quota import SlotQuota


class SlotQuotaCapable(ABC):
    """Only the current offer limits the slots an organization may hold."""

    @abstractmethod
    async def slot_quotas(self, access: GandiAccess) -> tuple[SlotQuota, ...]:
        """The slot quota of each mailbox type."""
