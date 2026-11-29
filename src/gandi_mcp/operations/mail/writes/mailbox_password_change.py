# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Change of the password of a mailbox, typed outside the model."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.confirmation.secret_input import SecretInput
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.exceptions import InvalidMailboxPasswordError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mailbox_password_policy import MAX_LENGTH, password_problems
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue


class MailboxPasswordChange(MailTargetWrite):
    """Change the password of a mailbox (algorithm D.4).

    From a model tool, the password is a secret typed on the confirmation page
    (ADR 11); from the App, it is given (``preset``) and no confirmation is asked.
    It never appears in a result, a log or a message.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        preset: SecretValue | None = None,
    ) -> None:
        """Raises: InvalidMailInputError, InvalidMailboxPasswordError."""
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)
        if preset is not None and password_problems(preset):
            raise InvalidMailboxPasswordError("the password does not follow the rules")
        self._preset = preset

    @property
    def name(self) -> str:
        return "mail.mailbox_password_set"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CHANGE_PASSWORD

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return (SecretInput(messages.MAILBOX_PASSWORD, MAX_LENGTH),)

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        if secret is None:
            return []
        return [LocalizedText(item) for item in password_problems(secret)]

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        password = self._preset or (answer.secret if answer is not None else None)
        if password is None:  # pragma: no cover - checked by the executor
            raise InvalidMailboxPasswordError("the password is missing")
        change = MailboxChange(password=password)

        async def update(gateway: MailGateway) -> None:
            await gateway.update_mailbox(access, self.address, change)

        await self._services.selector.run(access, self._domain, update)
