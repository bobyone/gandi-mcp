# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Finding the address a mail reference designates."""

import logging

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.page_request import PageRequest
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import MailReferenceNotFoundError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_codec import MailReferenceCodec
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind

PER_PAGE = 100
MAX_PAGES = 50
"""A domain with more than 5,000 mailboxes or forwards is searched in part only."""

type Key = tuple[str, str, MailReferenceKind]

logger = logging.getLogger(__name__)


class MailReferenceResolver:
    """List the mailboxes or the mail forwards of the domain and encode each address.

    What was found is kept for the life of the process, per account, domain and
    kind; an unknown reference lists the domain again once.
    """

    def __init__(self, selector: MailGatewaySelector, codec: MailReferenceCodec) -> None:
        self._selector = selector
        self._codec = codec
        self._known: dict[Key, dict[MailReference, Address]] = {}

    async def resolve(
        self, access: GandiAccess, identity: str, domain: DomainName, reference: MailReference
    ) -> Address:
        """The address of the mailbox or mail forward the reference designates.

        Raises:
            MailReferenceNotFoundError: if no item of the domain has this reference.
            MailDomainNotFoundError, GandiError: from the gateway.
        """
        key = (identity, domain.value, reference.kind)
        found = self._known.get(key, {}).get(reference)
        if found is None:
            self._known[key] = await self._listed(access, identity, domain, reference.kind)
            found = self._known[key].get(reference)
        if found is None:
            raise MailReferenceNotFoundError("no item of the domain has this mail reference")
        return found

    async def in_use(self, access: GandiAccess, identity: str, address: Address) -> bool:
        """Whether a mailbox or a mail forward of its domain has this address.

        The domain is listed again for this check, so that it sees the latest
        writes. An alias of a mailbox is not seen: Gandi refuses it as a conflict.

        Raises:
            MailDomainNotFoundError, GandiError: from the gateway.
        """
        self.forget(identity, address.domain)
        for kind in MailReferenceKind:
            reference = await self._codec.encode(identity, kind, address)
            try:
                await self.resolve(access, identity, address.domain, reference)
            except MailReferenceNotFoundError:
                continue
            return True
        return False

    def forget(self, identity: str, domain: DomainName) -> None:
        """Drop what was found for the domain, after a write changed it."""
        for kind in MailReferenceKind:
            self._known.pop((identity, domain.value, kind), None)

    async def _listed(
        self, access: GandiAccess, identity: str, domain: DomainName, kind: MailReferenceKind
    ) -> dict[MailReference, Address]:
        listed: dict[MailReference, Address] = {}
        for number in range(1, MAX_PAGES + 1):
            page = PageRequest(number, PER_PAGE)

            async def read(
                gateway: MailGateway, page: PageRequest = page
            ) -> tuple[list[Address], int]:
                """The addresses kept on the page, and the number of items Gandi returned."""
                if kind is MailReferenceKind.MAILBOX:
                    mailboxes = await gateway.mailboxes(access, domain, page)
                    return [item.address for item in mailboxes.items], mailboxes.returned
                forwards = await gateway.forwards(access, domain, page)
                return [item.source for item in forwards.items], forwards.returned

            addresses, returned = await self._selector.run(access, domain, read)
            for address in addresses:
                listed[await self._codec.encode(identity, kind, address)] = address
            if returned < PER_PAGE:
                break
        else:
            logger.warning("mail references searched in the first %d pages only", MAX_PAGES)
        return listed
