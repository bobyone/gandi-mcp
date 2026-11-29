# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Creation of a mailbox, its address and password typed outside the model."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.confirmation.secret_input import SecretInput
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.address import MAX_LOCAL_PART, Address
from gandi_mcp.mail.changes.autorenew_change import DURATIONS
from gandi_mcp.mail.changes.new_mailbox import NewMailbox
from gandi_mcp.mail.exceptions import (
    AddressInUseError,
    InvalidMailboxPasswordError,
    InvalidMailInputError,
    NoFreeSlotError,
)
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.mail.mailbox_password_policy import MAX_LENGTH, password_problems
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.mail.writes.typed_values import (
    ALIASES_LENGTH,
    alias_problems,
    lines,
    local_part_problems,
    typed,
)
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

LOCAL_PART = "local_part"
ALIASES = "aliases"
MAX_TYPE = 64


class MailboxCreation(MailWrite):
    """Create a mailbox in a free slot of its type (algorithm C).

    From a model tool, the address, the password and the aliases are typed on the
    confirmation page (ADR 17, ADR 20); from the App, they are given (``preset``)
    and no confirmation is asked. A domain without a free slot of the type is
    refused before anything is asked: a slot is bought first, with its own order.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        mailbox_type: str,
        *,
        duration_months: int = 12,
        preset: NewMailbox | None = None,
    ) -> None:
        """Raises: InvalidMailInputError, InvalidMailboxPasswordError."""
        super().__init__(services, identity, domain)
        if not mailbox_type.strip() or len(mailbox_type) > MAX_TYPE:
            raise InvalidMailInputError(f"a mailbox type has 1 to {MAX_TYPE} characters")
        if duration_months not in DURATIONS:
            raise InvalidMailInputError("a slot is paid for 1 or 12 months")
        if preset is not None:
            if preset.address.domain != domain:
                raise InvalidMailInputError("the address is not of the domain")
            if password_problems(preset.password):
                raise InvalidMailboxPasswordError("the password does not follow the rules")
            if alias_problems(preset.aliases, domain):
                raise InvalidMailInputError("an alias is not valid")
        self._type = mailbox_type.strip()
        self._months = duration_months
        self._preset = preset
        self.show(mailbox_type=self._type)

    @property
    def name(self) -> str:
        return "mail.mailbox_create"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CREATE_MAILBOX

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "type": self._type, "months": self._months}

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return (
            PrivateTextInput(messages.LOCAL_PART, MAX_LOCAL_PART, key=LOCAL_PART),
            SecretInput(messages.MAILBOX_PASSWORD, MAX_LENGTH),
            PrivateListInput(messages.ALIASES, ALIASES_LENGTH, key=ALIASES, required=False),
        )

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        problems = local_part_problems(typed(private_values, LOCAL_PART), self._domain)
        if secret is not None:
            problems += [LocalizedText(item) for item in password_problems(secret)]
        return problems + alias_problems(lines(private_values, ALIASES), self._domain)

    async def ready(self, access: GandiAccess) -> None:
        gateway = await self.gateway(access)
        free = await gateway.has_free_slot(access, self._domain, self._type, self._months)
        if free is False:
            raise NoFreeSlotError("no free slot of this mailbox type")

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        mailbox = self._mailbox(answer)
        if await self.in_use(access, mailbox.address):
            raise AddressInUseError("the address is already used in the domain")

        async def create(gateway: MailGateway) -> None:
            await gateway.create_mailbox(access, mailbox)

        await self._services.selector.run(access, self._domain, create)
        return {
            "mailbox": await self.reference(MailReferenceKind.MAILBOX, mailbox.address),
            "state": "being_created",
        }

    def _mailbox(self, answer: ConfirmationAnswer | None) -> NewMailbox:
        if self._preset is not None:
            return self._preset
        if answer is None or answer.secret is None:  # pragma: no cover - checked by the executor
            raise InvalidMailInputError("the address and the password are missing")
        values = answer.private_values
        return NewMailbox(
            Address(typed(values, LOCAL_PART), self._domain),
            self._type,
            answer.secret,
            lines(values, ALIASES),
            self._months,
        )
