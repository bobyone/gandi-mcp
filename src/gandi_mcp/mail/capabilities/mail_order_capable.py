# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of ordering mailbox renewals and slots (current offer, ADR 21)."""

from abc import ABC, abstractmethod

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.changes.slot_order import SlotOrder


class MailOrderCapable(ABC):
    """Only the current offer gives the prices of its orders, so only it orders.

    Each order returns the Gandi answer, which the ``OrderExecutor`` reads (a dry run
    answer, or the accepted order).
    """

    @property
    @abstractmethod
    def renewal_dry_run(self) -> bool:
        """Whether Gandi checks a renewal with a dry run."""

    @abstractmethod
    async def renew_mailbox(
        self,
        access: GandiAccess,
        address: Address,
        duration_months: int,
        organization: OrganizationId | None,
        *,
        dry_run: bool = False,
    ) -> GandiResponse:
        """Renew a mailbox for a duration, paid by the organization."""

    @abstractmethod
    async def purchase_slots(
        self, access: GandiAccess, order: SlotOrder, organization: OrganizationId | None
    ) -> GandiResponse:
        """Buy slots, paid by the organization."""
