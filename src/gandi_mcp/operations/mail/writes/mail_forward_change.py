# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Replacement of the destinations of a mail forward, typed outside the model."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.mail.writes.typed_values import (
    DESTINATIONS_LENGTH,
    destination_problems,
    lines,
)
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

DESTINATIONS = "destinations"


class MailForwardChange(MailTargetWrite):
    """Replace the destinations of a mail forward (algorithm F.2).

    From a model tool, the new list is typed on the confirmation page; from the
    App, it is given (``preset``) and no confirmation is asked.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        preset: tuple[str, ...] | None = None,
    ) -> None:
        """Raises: InvalidMailInputError."""
        super().__init__(services, identity, domain, reference, MailReferenceKind.FORWARD)
        if preset is not None and destination_problems(preset):
            raise InvalidMailInputError("a destination is not valid")
        self._preset = preset

    @property
    def name(self) -> str:
        return "mail.forward_update"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CHANGE_FORWARD

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return (
            PrivateListInput(messages.FORWARD_DESTINATIONS, DESTINATIONS_LENGTH, key=DESTINATIONS),
        )

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        return destination_problems(lines(private_values, DESTINATIONS))

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        destinations = self._preset
        if destinations is None:
            destinations = lines(answer.private_values, DESTINATIONS) if answer else ()
        chosen = destinations

        async def update(gateway: MailGateway) -> None:
            await gateway.update_forward(access, self.address, chosen)

        await self._services.selector.run(access, self._domain, update)
