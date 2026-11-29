# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of purging the content of a mailbox (legacy offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address


class PurgeCapable(ABC):
    """Only the legacy offer deletes the content of a mailbox while keeping it."""

    @abstractmethod
    async def purge_mailbox(self, access: GandiAccess, address: Address) -> None:
        """Delete all the content of a mailbox, which is kept (asynchronous)."""
