# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Creation of a mail forward, its source and destinations typed outside the model."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.address import MAX_LOCAL_PART, Address
from gandi_mcp.mail.exceptions import AddressInUseError, InvalidMailInputError
from gandi_mcp.mail.mail_forward import MailForward
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.mail.writes.typed_values import (
    DESTINATIONS_LENGTH,
    destination_problems,
    lines,
    local_part_problems,
    typed,
)
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

SOURCE = "source"
DESTINATIONS = "destinations"


class MailForwardCreation(MailWrite):
    """Create a mail forward of a free address of the domain (algorithm F.1).

    From a model tool, the source and the destinations are typed on the
    confirmation page (ADR 17); from the App, they are given (``preset``) and no
    confirmation is asked.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        preset: MailForward | None = None,
    ) -> None:
        """Raises: InvalidMailInputError."""
        super().__init__(services, identity, domain)
        if preset is not None and (
            preset.source.domain != domain or destination_problems(preset.destinations)
        ):
            raise InvalidMailInputError("the mail forward is not valid for the domain")
        self._preset = preset

    @property
    def name(self) -> str:
        return "mail.forward_create"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CREATE_FORWARD

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return (
            PrivateTextInput(messages.FORWARD_SOURCE, MAX_LOCAL_PART, key=SOURCE),
            PrivateListInput(messages.FORWARD_DESTINATIONS, DESTINATIONS_LENGTH, key=DESTINATIONS),
        )

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        problems = local_part_problems(typed(private_values, SOURCE), self._domain)
        return problems + destination_problems(lines(private_values, DESTINATIONS))

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        forward = self._forward(answer)
        if await self.in_use(access, forward.source):
            raise AddressInUseError("the address is already used in the domain")

        async def create(gateway: MailGateway) -> None:
            await gateway.create_forward(access, forward.source, forward.destinations)

        await self._services.selector.run(access, self._domain, create)
        return {"mail_forward": await self.reference(MailReferenceKind.FORWARD, forward.source)}

    def _forward(self, answer: ConfirmationAnswer | None) -> MailForward:
        if self._preset is not None:
            return self._preset
        values = answer.private_values if answer is not None else {}
        return MailForward(
            Address(typed(values, SOURCE), self._domain), lines(values, DESTINATIONS)
        )
