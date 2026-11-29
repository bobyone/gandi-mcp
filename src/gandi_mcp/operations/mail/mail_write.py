# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a change of the Gandi mail, through the mail gateways."""

from abc import abstractmethod
from collections.abc import Mapping

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.address import Address
from gandi_mcp.mail.exceptions import InvalidMailInputError, MailReferenceNotFoundError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.operation import Operation
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class MailWrite(Operation):
    """A change of a mail domain, made through the gateway of its offer (template method).

    1. ``prepare`` (before the confirmation) and ``execute`` (on resume too) call
       :meth:`ready`, which reads what the change needs: the address of a mail
       reference, the current state shown in the confirmation.
    2. ``describe`` shows :attr:`description` with the domain and what was read;
       the description may hold an address, so the confirmation is only asked on
       the local page (ADR 22).
    3. ``execute`` makes the change (:meth:`change`), then forgets the mail
       references of the domain, which the change may have altered. Its result
       never holds an address: a mail reference stands for it.
    """

    def __init__(self, services: MailServices, identity: str, domain: DomainName) -> None:
        """``identity`` is the stable identity of the account, for the mail references."""
        self._services = services
        self._identity = identity
        self._domain = domain
        self._shown: dict[str, object] = {}
        self._ready = False

    @property
    def description(self) -> Message:
        """What the confirmation says, with the parameters given to :meth:`show`.

        A confirmed write overrides it; by default, the name of the operation.
        """
        return Message(self.name)

    @property
    def private_description(self) -> bool:
        return True

    def parameters(self) -> Mapping[str, JsonValue]:
        return {"domain": self._domain.value}

    def describe(self) -> LocalizedText:
        return LocalizedText(self.description, {"domain": self._domain.unicode, **self._shown})

    def show(self, **params: object) -> None:
        """Add parameters to the description of the confirmation."""
        self._shown.update(params)

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        await self._once(GandiAccess(client, environment, token))

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        access = GandiAccess(client, environment, token)
        await self._once(access)
        try:
            data = await self.change(access, answer)
        finally:
            self._services.references.forget(self._identity, self._domain)
        return GandiResponse(200, data)

    async def ready(self, access: GandiAccess) -> None:
        """Read what the change and its description need; nothing by default.

        Raises:
            MailError, GandiError: if it cannot be read (nothing is changed).
        """
        return None

    @abstractmethod
    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        """Make the change; the result shown, without any address.

        Raises:
            MailError, GandiError.
        """

    async def gateway(self, access: GandiAccess) -> MailGateway:
        """The gateway of the offer of the domain."""
        return await self._services.selector.gateway(access, self._domain)

    async def reference(self, kind: MailReferenceKind, address: Address) -> str:
        """The mail reference of an address, to show instead of it."""
        return (await self._services.codec.encode(self._identity, kind, address)).value

    async def in_use(self, access: GandiAccess, address: Address) -> bool:
        """Whether a mailbox or a mail forward of the domain has the address."""
        return await self._services.references.in_use(access, self._identity, address)

    async def _once(self, access: GandiAccess) -> None:
        if not self._ready:
            await self.ready(access)
            self._ready = True


class MailTargetWrite(MailWrite):
    """A change of one mailbox or mail forward, designated by its mail reference.

    :meth:`ready` finds the address of the reference among the domain's and shows
    it in the description (``address``).
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        kind: MailReferenceKind,
    ) -> None:
        """Raises: InvalidMailInputError if the reference is not of ``kind``."""
        super().__init__(services, identity, domain)
        if reference.kind is not kind:
            raise InvalidMailInputError(f"this mail reference is not a {kind.name.lower()}'s")
        self._reference = reference
        self._address: Address | None = None

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "reference": self._reference.value}

    @property
    def address(self) -> Address:
        """The address of the target, once :meth:`ready` found it."""
        if self._address is None:  # pragma: no cover - ready always runs first
            raise MailReferenceNotFoundError("the mail reference was not resolved")
        return self._address

    async def ready(self, access: GandiAccess) -> None:
        self._address = await self._services.references.resolve(
            access, self._identity, self._domain, self._reference
        )
        self.show(address=self._address.value)
        await self.read_target(access)

    async def read_target(self, access: GandiAccess) -> None:
        """Read more about the target, for the description; nothing by default."""
        return None

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        await self.change_target(access, answer)
        return {"reference": self._reference.value}

    @abstractmethod
    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        """Make the change of the target.

        Raises:
            MailError, GandiError.
        """
