# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of the mail domains the current offer can list."""

from collections.abc import Mapping

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.capabilities.mail_domain_list_capable import MailDomainListCapable
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.operations.mail.mail_read import MailRead


class MailDomainsRead(MailRead):
    """The mail domains of the current offer, with their free slots.

    The legacy offer lists no domain: a domain of that offer is read by its name.
    """

    @property
    def name(self) -> str:
        return "mail.domains"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        selector = self._services.selector
        listing = selector.capability(selector.for_offer(MailOffer.CURRENT), MailDomainListCapable)
        domains = await listing.mail_domains(access)
        return [self._view.domain(domain) for domain in domains], len(domains)
