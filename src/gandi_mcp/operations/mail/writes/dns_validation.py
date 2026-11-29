# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check by Gandi of the mail records of the zone of a domain (current offer)."""

from collections.abc import Mapping

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.gandi.gandi_access import GandiAccess
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.mail.capabilities.dns_validation_capable import DNS_RECORDS, DnsValidationCapable
from gandi_mcp.mail.exceptions import InvalidMailInputError
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write import MailWrite
from gandi_mcp.operations.operation_category import OperationCategory


class DnsValidation(MailWrite):
    """Ask Gandi to check the mail records of the zone (algorithm H.1).

    The check runs at Gandi: its result is read afterwards with the mail domain.
    A plain write, not confirmed; the legacy offer is refused.
    """

    def __init__(
        self,
        services: MailServices,
        identity: str,
        domain: DomainName,
        records: tuple[str, ...] = DNS_RECORDS,
    ) -> None:
        """Raises: InvalidMailInputError if a record is not ``dkim``, ``spf`` or ``txt``."""
        super().__init__(services, identity, domain)
        chosen = tuple(dict.fromkeys(item.strip().lower() for item in records))
        if not chosen or not set(chosen) <= set(DNS_RECORDS):
            raise InvalidMailInputError("the records to check are dkim, spf or txt")
        self._records = chosen

    @property
    def name(self) -> str:
        return "mail.dns_validate"

    @property
    def category(self) -> OperationCategory:
        return OperationCategory.WRITE

    @property
    def private_description(self) -> bool:
        return False

    def parameters(self) -> Mapping[str, JsonValue]:
        return {**super().parameters(), "records": list(self._records)}

    async def change(self, access: GandiAccess, answer: ConfirmationAnswer | None) -> JsonValue:
        gateway = await self.gateway(access)
        validator = self._services.selector.capability(gateway, DnsValidationCapable)
        await validator.validate_dns(access, self._domain, self._records)
        return {"records": list(self._records), "state": "being_checked"}
