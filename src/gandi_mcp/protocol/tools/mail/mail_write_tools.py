# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Model tools changing the Gandi mail: no address ever goes through the model (ADR 20).

The addresses, passwords, aliases, destinations and responder messages are typed
by the user on the confirmation page; the model designates the mailboxes and mail
forwards by their mail reference.
"""

from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp_types import ToolAnnotations
from pydantic import Field

from gandi_mcp.operations.mail.mail_write_factory import MailWriteFactory
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.domains.domain_order_runner import (
    BILLABLE,
    DomainOrderRunner,
    PayingOrganizationParameter,
)
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    CONFIRMED_RULES,
    DESTRUCTIVE,
    WRITE,
    AccountParameter,
    ConfirmationIdParameter,
    EndpointToolRunner,
)
from gandi_mcp.protocol.tools.mail.mail_parameters import (
    MailboxReferenceParameter,
    MailboxTypeParameter,
    MailDomainParameter,
    MailForwardReferenceParameter,
    MonthsParameter,
)

TYPED = (
    " The user types the private values (addresses, password, message) on the "
    "confirmation page, never in the conversation: do not ask for them."
)
LEGACY_ONLY = " Legacy mail offer only (deprecated Email API)."
CURRENT_ONLY = " Current mail offer only (Mailbox API)."
PRIVACY = " Results give mail references (mbx-..., fwd-...), never addresses."
DateParameter = Annotated[
    str | None,
    Field(
        default=None,
        description="ISO 8601 date and time, e.g. 2026-12-24T18:00:00Z (UTC when no offset).",
        max_length=64,
    ),
]
SettingParameter = Annotated[
    Literal["active", "inactive"] | None,
    Field(default=None, description="active or inactive; the current value when omitted."),
]
SlotParameter = Annotated[
    str, Field(description="Identifier of a free slot, as listed by mail_slots.", max_length=20)
]
RecordsParameter = Annotated[
    list[Literal["dkim", "spf", "txt"]] | None,
    Field(default=None, description="Records to check; dkim, spf and txt when omitted."),
]

TOOLS: dict[str, tuple[str, str, ToolAnnotations]] = {
    "mail_mailbox_create": (
        "Create a mailbox",
        "Create a mailbox of a type in a mail domain, in a free slot of that type (see "
        "mail_slots; buy one with mail_slot_purchase when listed, or at Gandi)."
        + TYPED
        + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_mailbox_aliases_set": (
        "Replace the aliases of a mailbox",
        "Replace all the aliases of a mailbox with the list the user types (empty to "
        "remove them all)." + TYPED + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_mailbox_responder_set": (
        "Set the responder of a mailbox",
        "Turn the responder of a mailbox on, between optional dates, or off. To turn it "
        "on, the user types its message." + TYPED + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_mailbox_autorenew_set": (
        "Set the automatic renewal of a mailbox",
        "Turn the automatic renewal of a mailbox on, every 1 or 12 months, or off. The "
        "renewals are charged by Gandi when they happen.",
        WRITE,
    ),
    "mail_mailbox_password_set": (
        "Change the password of a mailbox",
        "Change the password of a mailbox: 8 to 200 characters, one upper-case letter, "
        "three digits and one special character." + TYPED + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_mailbox_delete": (
        "Delete a mailbox",
        "Delete a mailbox and all its messages, for good; its slot becomes free." + CONFIRMED_RULES,
        DESTRUCTIVE,
    ),
    "mail_mailbox_purge": (
        "Purge a mailbox",
        "Delete all the messages of a mailbox, for good; the mailbox is kept."
        + LEGACY_ONLY
        + CONFIRMED_RULES,
        DESTRUCTIVE,
    ),
    "mail_forward_create": (
        "Create a mail forward",
        "Create a mail forward in a mail domain: an address of the domain sending its "
        "mail to one or more destinations, without a mailbox." + TYPED + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_forward_update": (
        "Replace the destinations of a mail forward",
        "Replace the destinations of a mail forward with the list the user types."
        + TYPED
        + CONFIRMED_RULES,
        WRITE,
    ),
    "mail_forward_delete": (
        "Delete a mail forward",
        "Delete a mail forward." + CONFIRMED_RULES,
        DESTRUCTIVE,
    ),
    "mail_slot_refund": (
        "Refund a mailbox slot",
        "Give back a free, refundable slot of a domain; the unused time is refunded."
        + LEGACY_ONLY
        + CONFIRMED_RULES,
        DESTRUCTIVE,
    ),
    "mail_dns_validate": (
        "Check the mail records of a zone",
        "Ask Gandi to check the mail records (DKIM, SPF, TXT) of the zone of a domain; "
        "the check runs at Gandi: read the result with mail_domain afterwards." + CURRENT_ONLY,
        WRITE,
    ),
    "mail_settings_set": (
        "Set the mail settings of a domain",
        "Set the antispam and DKIM of every mailbox of a domain." + LEGACY_ONLY + CONFIRMED_RULES,
        DESTRUCTIVE,
    ),
    "mail_mailbox_renew": (
        "Renew a mailbox",
        "Renew a mailbox for 1 or 12 months, at the price shown on the confirmation."
        + CURRENT_ONLY
        + CONFIRMED_RULES,
        BILLABLE,
    ),
    "mail_slot_purchase": (
        "Buy mailbox slots",
        "Buy slots of a mailbox type, paid by the month or for 12 months, at the price "
        "shown on the confirmation; each slot can then hold one mailbox."
        + CURRENT_ONLY
        + CONFIRMED_RULES,
        BILLABLE,
    ),
}
# Behind the ``features.mail_orders`` flag: their price is not yet checked against
# what Gandi charges (ADR 23).
ORDER_TOOLS = frozenset({"mail_mailbox_renew", "mail_slot_purchase"})


class MailWriteTools(ToolModule):
    """The changes and orders of the mailboxes, mail forwards, slots and settings."""

    def __init__(
        self,
        runner: EndpointToolRunner,
        orders: DomainOrderRunner,
        writes: MailWriteFactory,
        *,
        orders_enabled: bool = False,
    ) -> None:
        """``runner`` and ``orders`` must hide addresses from their results (ADR 20).
        The mail orders are registered only when ``orders_enabled`` (ADR 23)."""
        self._runner = runner
        self._orders = orders
        self._writes = writes
        self._orders_enabled = orders_enabled

    def register(self, server: MCPServer) -> None:
        for name, function in (
            ("mail_mailbox_create", self.mail_mailbox_create),
            ("mail_mailbox_aliases_set", self.mail_mailbox_aliases_set),
            ("mail_mailbox_responder_set", self.mail_mailbox_responder_set),
            ("mail_mailbox_autorenew_set", self.mail_mailbox_autorenew_set),
            ("mail_mailbox_password_set", self.mail_mailbox_password_set),
            ("mail_mailbox_delete", self.mail_mailbox_delete),
            ("mail_mailbox_purge", self.mail_mailbox_purge),
            ("mail_forward_create", self.mail_forward_create),
            ("mail_forward_update", self.mail_forward_update),
            ("mail_forward_delete", self.mail_forward_delete),
            ("mail_slot_refund", self.mail_slot_refund),
            ("mail_dns_validate", self.mail_dns_validate),
            ("mail_settings_set", self.mail_settings_set),
            ("mail_mailbox_renew", self.mail_mailbox_renew),
            ("mail_slot_purchase", self.mail_slot_purchase),
        ):
            if name in ORDER_TOOLS and not self._orders_enabled:
                continue
            title, description, annotations = TOOLS[name]
            server.add_tool(
                function,
                name=name,
                title=title,
                description=description + PRIVACY,
                annotations=annotations,
            )

    async def mail_mailbox_create(
        self,
        domain: MailDomainParameter,
        mailbox_type: MailboxTypeParameter,
        ctx: Context[Any, Any],
        *,
        duration_months: MonthsParameter = 12,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Create a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_create(account, domain, mailbox_type, duration_months),
            account,
            confirmation_id,
        )

    async def mail_mailbox_aliases_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Replace the aliases of a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_aliases(account, domain, mailbox),
            account,
            confirmation_id,
        )

    async def mail_mailbox_responder_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        activated: Annotated[bool, Field(description="Whether the responder is on.")],
        ctx: Context[Any, Any],
        *,
        starts_at: DateParameter = None,
        ends_at: DateParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Set the responder of a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_responder(
                account,
                domain,
                mailbox,
                activated=activated,
                starts_at=starts_at,
                ends_at=ends_at,
            ),
            account,
            confirmation_id,
        )

    async def mail_mailbox_autorenew_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        activated: Annotated[bool, Field(description="Whether it is renewed automatically.")],
        ctx: Context[Any, Any],
        *,
        duration_months: Annotated[
            Literal[1, 12] | None,
            Field(default=None, description="Months of each renewal; required to turn it on."),
        ] = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Set the automatic renewal of a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_autorenew(
                account, domain, mailbox, activated, duration_months
            ),
            account,
        )

    async def mail_mailbox_password_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Change the password of a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_password(account, domain, mailbox),
            account,
            confirmation_id,
        )

    async def mail_mailbox_delete(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Delete a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_delete(account, domain, mailbox),
            account,
            confirmation_id,
        )

    async def mail_mailbox_purge(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Purge a mailbox."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.mailbox_purge(account, domain, mailbox),
            account,
            confirmation_id,
        )

    async def mail_forward_create(
        self,
        domain: MailDomainParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Create a mail forward."""
        return await self._runner.write_operation(
            ctx, lambda: self._writes.forward_create(account, domain), account, confirmation_id
        )

    async def mail_forward_update(
        self,
        domain: MailDomainParameter,
        mail_forward: MailForwardReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Replace the destinations of a mail forward."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.forward_update(account, domain, mail_forward),
            account,
            confirmation_id,
        )

    async def mail_forward_delete(
        self,
        domain: MailDomainParameter,
        mail_forward: MailForwardReferenceParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Delete a mail forward."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.forward_delete(account, domain, mail_forward),
            account,
            confirmation_id,
        )

    async def mail_slot_refund(
        self,
        domain: MailDomainParameter,
        slot: SlotParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Refund a free slot."""
        return await self._runner.write_operation(
            ctx, lambda: self._writes.slot_refund(account, domain, slot), account, confirmation_id
        )

    async def mail_dns_validate(
        self,
        domain: MailDomainParameter,
        ctx: Context[Any, Any],
        *,
        records: RecordsParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Ask Gandi to check the mail records of a zone."""
        return await self._runner.write_operation(
            ctx, lambda: self._writes.dns_validate(account, domain, records), account
        )

    async def mail_settings_set(
        self,
        domain: MailDomainParameter,
        ctx: Context[Any, Any],
        *,
        antispam: SettingParameter = None,
        dkim: SettingParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Set the mail settings of a domain."""
        return await self._runner.write_operation(
            ctx,
            lambda: self._writes.settings(account, domain, antispam, dkim),
            account,
            confirmation_id,
        )

    async def mail_mailbox_renew(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        duration_months: MonthsParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
        paying_organization: PayingOrganizationParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Renew a mailbox."""
        return await self._orders.order(
            ctx,
            lambda: self._writes.mailbox_renew(account, domain, mailbox, duration_months),
            account,
            confirmation_id,
            paying_organization,
        )

    async def mail_slot_purchase(
        self,
        domain: MailDomainParameter,
        mailbox_type: MailboxTypeParameter,
        duration_months: MonthsParameter,
        ctx: Context[Any, Any],
        *,
        quantity: Annotated[int, Field(description="Number of slots, 1 to 100.", ge=1, le=100)] = 1,
        autorenew: Annotated[
            bool, Field(description="Whether the slots are renewed automatically.")
        ] = False,
        account: AccountParameter = None,
        paying_organization: PayingOrganizationParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Buy mailbox slots."""
        return await self._orders.order(
            ctx,
            lambda: self._writes.slot_purchase(
                account,
                domain,
                mailbox_type=mailbox_type,
                duration_months=duration_months,
                quantity=quantity,
                autorenew=autorenew,
            ),
            account,
            confirmation_id,
            paying_organization,
        )
