# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Refund of a free slot of a domain (legacy offer)."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.capabilities.slot_refund_capable import SlotRefundCapable
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.operation_category import OperationCategory

MAX_SLOT_ID = 20


class SlotRefund(MailWrite):
    """Give back a free, refundable slot of a domain (algorithm G.2).

    Only the legacy offer refunds: the current one is refused before the
    confirmation. The description names the slot, not an address.
    """

    def __init__(
        self, services: MailServices, identity: str, domain: DomainName, slot_id: str
    ) -> None:
        """Raises: InvalidMailInputError if the slot identifier is not a number."""
        super().__init__(services, identity, domain)
        slot = slot_id.strip()
        if not slot.isascii() or not slot.isdigit() or len(slot) > MAX_SLOT_ID:
            raise InvalidMailInputError("a slot identifier of the legacy offer is a number")
        self._slot = slot
        self.show(slot=slot)

    @property
    def name(self) -> str:
        return "mail.slot_refund"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.DESTRUCTIVE

    @property
    def description(self) -> Message:
        return messages.REFUND_SLOT

    @property
    def private_description(self) -> bool:
        return False

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "slot": self._slot}

    async def ready(self, access: GandiAccess) -> None:
        self._services.selector.capability(await self.gateway(access), SlotRefundCapable)

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        gateway = await self.gateway(access)
        refunder = self._services.selector.capability(gateway, SlotRefundCapable)
        await refunder.refund_slot(access, self._domain, self._slot)
        return {"slot": self._slot, "state": "refunded"}
