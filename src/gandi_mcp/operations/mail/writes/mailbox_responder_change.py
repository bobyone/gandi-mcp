# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Change of the responder of a mailbox, its message typed outside the model."""

from collections.abc import Mapping
from datetime import datetime

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.private.private_long_text_input import PrivateLongTextInput
from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.changes.mailbox_change import MailboxChange
from gandi_mcp.mail.changes.responder_change import MAX_MESSAGE, ResponderChange
from gandi_mcp.mail.exceptions import InvalidResponderError
from gandi_mcp.mail.mail_gateway import MailGateway
from gandi_mcp.mail.mail_reference import MailReference
from gandi_mcp.mail.mail_reference_kind import MailReferenceKind
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailTargetWrite
from gandi_mcp.operations.mail.writes.typed_values import typed
from gandi_mcp.operations.operation_category import OperationCategory

MESSAGE = "message"


def _date(moment: datetime | None) -> str | None:
    return moment.isoformat() if moment is not None else None


class MailboxResponderChange(MailTargetWrite):
    """Turn the responder of a mailbox on, with its message and dates, or off (D.2).

    The dates are not personal data and come from the tool. Turning it on with no
    message given asks for the message on the confirmation page (ADR 17): that is
    the model tool. The App gives the message and is not asked to confirm.
    Turning it off asks nothing.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        reference: MailReference,
        *,
        activated: bool,
        starts_at: datetime | None = None,
        ends_at: datetime | None = None,
        message: str | None = None,
    ) -> None:
        """Raises: InvalidMailInputError, InvalidResponderError (dates in the wrong order,
        message too long)."""
        super().__init__(services, identity, domain, reference, MailReferenceKind.MAILBOX)
        self._typed = activated and message is None
        self._responder = ResponderChange(
            activated, "-" if self._typed else message, starts_at, ends_at
        )

    @property
    def name(self) -> str:
        return "mail.mailbox_responder_set"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def description(self) -> Message:
        return messages.CHANGE_RESPONDER

    def parameters(self) -> Mapping[str, JsonValue]:
        return {
            **super().parameters(),
            "activated": self._responder.activated,
            "starts_at": _date(self._responder.starts_at),
            "ends_at": _date(self._responder.ends_at),
        }

    def inputs(self) -> tuple[ConfirmationInput, ...]:
        if not self._typed:
            return ()
        return (PrivateLongTextInput(messages.RESPONDER_MESSAGE, MAX_MESSAGE, key=MESSAGE),)

    async def change_target(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> None:
        responder = self._responder
        if self._typed:
            message = typed(answer.private_values, MESSAGE) if answer is not None else ""
            if not message:  # pragma: no cover - required by the input
                raise InvalidResponderError("a responder that is on has a message")
            responder = ResponderChange(True, message, responder.starts_at, responder.ends_at)
        change = MailboxChange(responder=responder)

        async def update(gateway: MailGateway) -> None:
            await gateway.update_mailbox(access, self.address, change)

        await self._services.selector.run(access, self._domain, update)
