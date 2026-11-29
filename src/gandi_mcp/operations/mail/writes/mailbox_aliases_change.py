# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Replacement of the aliases of a mailbox, typed outside the model."""

from collections.abc import Mapping, Sequence

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.mail.writes.typed_values import ALIASES_LENGTH, alias_problems, lines
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

ALIASES = "aliases"


class MailboxAliasesChange(MailTargetWrite):
    """Replace all the aliases of a mailbox (algorithm D.1).

    From a model tool, the new list is typed on the confirmation page, which says
    how many aliases the mailbox has now; an empty list removes them all. From the
    App, the list is given (``preset``) and no confirmation is asked.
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
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)
        if preset is not None and alias_problems(preset, domain):
            raise InvalidMailInputError("an alias is not valid")
        self._preset = preset

    @property
    def name(self) -> str:
        return "mail.mailbox_aliases_set"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CHANGE_ALIASES

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if self._preset is not None:
            return ()
        return (PrivateListInput(messages.ALIASES, ALIASES_LENGTH, key=ALIASES, required=False),)

    def validate_inputs(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        return alias_problems(lines(private_values, ALIASES), self._domain)

    async def read_target(self, access: GandiAccess) -> None:
        if self._preset is not None:
            return

        async def details(gateway: MailGateway) -> int:
            mailbox = await gateway.mailbox(access, self.address)
            return len(mailbox.aliases or ())

        self.show(count=await self._services.selector.run(access, self._domain, details))

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        aliases = self._preset
        if aliases is None:
            aliases = lines(answer.private_values, ALIASES) if answer is not None else ()
        change = MailboxChange(aliases=aliases)

        async def update(gateway: MailGateway) -> None:
            await gateway.update_mailbox(access, self.address, change)

        await self._services.selector.run(access, self._domain, update)
