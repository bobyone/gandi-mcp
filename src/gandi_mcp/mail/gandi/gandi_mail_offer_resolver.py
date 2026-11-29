# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Detection of the mail offer of a domain from the Gandi mail APIs (algorithm A)."""

import logging

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.exceptions import GandiNotFoundError
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.exceptions import MailDomainNotFoundError
from gandi_mcp.mail.gandi.current import current_mail_endpoints
from gandi_mcp.mail.gandi.gandi_values import integer, mapping, text
from gandi_mcp.mail.gandi.legacy import legacy_mail_endpoints
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.mail.mail_offer_resolver import MailOfferResolver

ACTIVE = "active"

logger = logging.getLogger(__name__)


class GandiMailOfferResolver(MailOfferResolver):
    """Ask the Email API for the offer of the domain, then the Mailbox API.

    1. ``email/offers/{domain}`` gives the offer of a domain registered at Gandi:
       active with a version 1 to 3 is the legacy offer, a later version the
       current one.
    2. Otherwise (unknown there, or inactive), ``mailbox/domains/{domain}`` answers
       for a domain of the current offer, including one registered elsewhere.
    3. Otherwise the domain has no Gandi mail.

    The offer is kept for the life of the process, per environment and domain.
    """

    def __init__(self) -> None:
        self._known: dict[tuple[Environment, str], MailOffer] = {}

    async def offer(self, access: GandiAccess, domain: DomainName) -> MailOffer:
        key = (access.environment, domain.value)
        known = self._known.get(key)
        if known is None:
            known = await self._detect(access, domain)
            self._known[key] = known
            logger.info("mail offer detected: %s", known.value)
        return known

    def forget(self, access: GandiAccess, domain: DomainName) -> None:
        self._known.pop((access.environment, domain.value), None)

    async def _detect(self, access: GandiAccess, domain: DomainName) -> MailOffer:
        try:
            response = await access.client.request(
                access.environment, access.token, "GET", legacy_mail_endpoints.offer(domain.value)
            )
        except GandiNotFoundError:
            pass
        else:
            data = mapping(response.data)
            version = integer(data.get("version"))
            if text(data.get("status")) == ACTIVE and version is not None:
                return (
                    MailOffer.LEGACY
                    if version in legacy_mail_endpoints.LEGACY_VERSIONS
                    else MailOffer.CURRENT
                )
        try:
            await access.client.request(
                access.environment, access.token, "GET", current_mail_endpoints.domain(domain.value)
            )
        except GandiNotFoundError as error:
            raise MailDomainNotFoundError("the domain has no Gandi mail") from error
        return MailOffer.CURRENT
