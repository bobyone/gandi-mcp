# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of one mailbox, designated by its mail reference."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mailbox import Mailbox
from gandi_mcp.mail.views.mail_view import MailView
from gandi_mcp.operations.mail.mail_read import MailRead
from gandi_mcp.operations.mail.mail_services import MailServices


class MailboxRead(MailRead):
    """Find the address of the reference among the domain's, then read the mailbox."""

    def __init__(
        self,
        services: MailServices,
        view: MailView,
        identity: str,
        domain: DomainName,
        reference: MailReference,
    ) -> None:
        """Raises: InvalidMailInputError if the reference is not a mailbox's."""
        super().__init__(services, view, identity)
        if reference.kind is not MailReferenceKind.MAILBOX:
            raise InvalidMailInputError("this mail reference is not a mailbox's")
        self._domain = domain
        self._reference = reference

    @property
    def name(self) -> str:
        return "mail.mailbox"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value, "reference": self._reference.value}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        address = await self._services.references.resolve(
            access, self._identity, self._domain, self._reference
        )

        async def details(gateway: MailGateway) -> Mailbox:
            return await gateway.mailbox(access, address)

        found = await self._services.selector.run(access, self._domain, details)
        return await self.shown_mailbox(found), None
