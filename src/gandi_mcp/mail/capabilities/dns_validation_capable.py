# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Capability of asking Gandi to check the mail records of a zone (current offer)."""

from abc import ABC, abstractmethod

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess

DNS_RECORDS = ("dkim", "spf", "txt")
"""The records Gandi can check, in this order."""


class DnsValidationCapable(ABC):
    """Only the current offer checks the zone of a domain registered elsewhere."""

    @abstractmethod
    async def validate_dns(
        self, access: GandiAccess, domain: DomainName, records: tuple[str, ...]
    ) -> None:
        """Start the check of the records (asynchronous); read the domain afterwards."""
