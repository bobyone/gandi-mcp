# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Change of the antispam and DKIM settings of a domain (legacy offer)."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.message import Message
from gandi_mcp.mail.capabilities.mail_settings_capable import SETTING_VALUES, MailSettingsCapable
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail import mail_messages as messages
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.operation_category import OperationCategory


def _setting(value: str | None) -> str | None:
    if value is None:
        return None
    chosen = value.strip().lower()
    if chosen not in SETTING_VALUES:
        raise InvalidMailInputError("a mail setting is active or inactive")
    return chosen


class MailSettingsChange(MailWrite):
    """Set the antispam and DKIM of every mailbox of a domain (algorithm H.2).

    Gandi takes both settings together: one not given keeps its current value,
    read before the change; a current antispam set on some mailboxes only
    (``mixed``) must be given. Confirmed, since it changes the filtering of every
    mailbox of the domain. Only the legacy offer has these settings.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        antispam: str | None = None,
        dkim: str | None = None,
    ) -> None:
        """Raises: InvalidMailInputError if a value is not active or inactive, or if
        neither is given."""
        super().__init__(services, identity, domain)
        self._given = (_setting(antispam), _setting(dkim))
        if self._given == (None, None):
            raise InvalidMailInputError("give the antispam, the DKIM or both")
        self._settings: tuple[str, str] | None = None

    @property
    def name(self) -> str:
        return "mail.settings_set"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.DESTRUCTIVE

    @property
    def description(self) -> Message:
        return messages.CHANGE_SETTINGS

    @property
    def private_description(self) -> bool:
        return False

    def parameters(self) -> Mapping[str, JsonValue]:
        antispam, dkim = self._given
        return {**super().parameters(), "antispam": antispam, "dkim": dkim}

    async def ready(self, access: GandiAccess) -> None:
        gateway = await self.gateway(access)
        self._services.selector.capability(gateway, MailSettingsCapable)
        settings = (await gateway.domain(access, self._domain)).settings
        antispam = self._given[0] or (settings.antispam if settings else None)
        dkim = self._given[1] or (settings.dkim if settings else None)
        if antispam not in SETTING_VALUES or dkim not in SETTING_VALUES:
            raise InvalidMailInputError("the current setting is mixed or unknown: give it")
        self._settings = (antispam, dkim)
        self.show(antispam=antispam, dkim=dkim)

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        if self._settings is None:  # pragma: no cover - filled by ready
            raise InvalidMailInputError("the settings were not read")
        antispam, dkim = self._settings
        gateway = await self.gateway(access)
        changer = self._services.selector.capability(gateway, MailSettingsCapable)
        await changer.change_settings(access, self._domain, antispam, dkim)
        return {"antispam": antispam, "dkim": dkim}
