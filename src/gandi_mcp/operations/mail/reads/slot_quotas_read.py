# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read of the slot quotas of the organization (current offer)."""

from collections.abc import Mapping

from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.capabilities.slot_quota_capable import SlotQuotaCapable
from gandi_mcp.mail.mail_offer import MailOffer
from gandi_mcp.operations.mail.mail_read import MailRead


class SlotQuotasRead(MailRead):
    """How many slots of each mailbox type the organization holds and may hold."""

    @property
    def name(self) -> str:
        return "mail.slot_quotas"

    def parameters(self) -> Mapping[str, JsonValue]:
        return {}

    async def read(self, access: GandiAccess) -> tuple[JsonValue, int | None]:
        selector = self._services.selector
        quotas = selector.capability(selector.for_offer(MailOffer.CURRENT), SlotQuotaCapable)
        found = await quotas.slot_quotas(access)
        return [self._view.quota(quota) for quota in found], len(found)
