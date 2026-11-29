# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of changing the mail settings of a domain (legacy offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess

SETTING_VALUES = frozenset({"active", "inactive"})


class MailSettingsCapable(ABC):
    """Only the legacy offer has antispam and DKIM settings per domain."""

    @abstractmethod
    async def change_settings(
        self, access: GandiAccess, domain: DomainName, antispam: str, dkim: str
    ) -> None:
        """Set the antispam and DKIM of the domain, each ``active`` or ``inactive``."""
