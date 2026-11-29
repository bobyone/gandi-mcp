# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""MCP App tools of the "Mailboxes" screen: the reads and writes with the addresses.

The App shows the addresses and gives the private values (addresses, password,
aliases, destinations, responder message) as arguments (ADR 20).
"""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context
from mcp_types import ToolAnnotations
from pydantic import Field

from gandi_mcp.operations.mail.mail_read_factory import MailReadFactory
from gandi_mcp.operations.mail.mail_write_factory import MailWriteFactory
from gandi_mcp.operations.operation import Operation
from gandi_mcp.protocol.app.accounts_app_tools import APP_ONLY
from gandi_mcp.protocol.app.app_resource import APP_URI
from gandi_mcp.protocol.app_module import AppModule
from gandi_mcp.protocol.error_presenter import AppOnlyToolError
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    AccountParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
)
from gandi_mcp.protocol.tools.mail.mail_parameters import (
    MailboxReferenceParameter,
    MailboxTypeParameter,
    MailDomainParameter,
    MailForwardReferenceParameter,
    MonthsParameter,
)
from gandi_mcp.protocol.tools.mail.mail_write_tools import DateParameter

READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=True)
WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=True)
LocalPartParameter = Annotated[
    str, Field(description="Part of the address before the @.", min_length=1, max_length=64)
]
PasswordParameter = Annotated[
    str, Field(description="Mailbox password.", min_length=8, max_length=200)
]
ListParameter = Annotated[
    list[Annotated[str, Field(max_length=254)]],
    Field(description="One item per entry.", max_length=100),
]
MessageParameter = Annotated[
    str | None, Field(default=None, description="Message of the responder.", max_length=16_384)
]


class MailAppTools(AppModule):
    """The reads with the addresses and the writes taking private values.

    The reads show the addresses, the aliases, the forward destinations and the
    responder message, which the model tools never show; the writes take them as
    arguments, as typed on the screen, and are not confirmed again. A result of a
    call made by the App never reaches the model (ADR 12); the tools are refused
    unless the client negotiated the MCP Apps extension, so that a client that does
    not render the App cannot hand those data to its model. Every other mail change
    goes through the model tools, with mail references.
    """

    def __init__(
        self,
        runner: EndpointToolRunner,
        accounts: AccountsTools,
        reads: MailReadFactory,
        writes: MailWriteFactory,
    ) -> None:
        """``runner`` must not hide addresses; ``reads`` must use the App view."""
        self._runner = runner
        self._accounts = accounts
        self._reads = reads
        self._writes = writes

    def register(self, apps: Apps) -> None:
        for name, description, function in (
            (
                "app_mail_mailboxes",
                "List the mailboxes of a mail domain with their addresses.",
                self.app_mail_mailboxes,
            ),
            (
                "app_mail_mailbox",
                "Show a mailbox with its address, aliases and responder message.",
                self.app_mail_mailbox,
            ),
            (
                "app_mail_forwards",
                "List the mail forwards of a mail domain with their addresses.",
                self.app_mail_forwards,
            ),
        ):
            apps.tool(
                resource_uri=APP_URI,
                visibility=APP_ONLY,
                name=name,
                description=description + " Only for the Gandi app.",
                annotations=READ,
            )(function)
        writes: tuple[tuple[str, str, Callable[..., Awaitable[dict[str, Any]]]], ...] = (
            ("app_mail_mailbox_create", "Create a mailbox.", self.app_mail_mailbox_create),
            (
                "app_mail_mailbox_aliases_set",
                "Replace the aliases of a mailbox.",
                self.app_mail_mailbox_aliases_set,
            ),
            (
                "app_mail_mailbox_responder_set",
                "Set the responder of a mailbox.",
                self.app_mail_mailbox_responder_set,
            ),
            (
                "app_mail_mailbox_password_set",
                "Change the password of a mailbox.",
                self.app_mail_mailbox_password_set,
            ),
            ("app_mail_forward_create", "Create a mail forward.", self.app_mail_forward_create),
            (
                "app_mail_forward_update",
                "Replace the destinations of a mail forward.",
                self.app_mail_forward_update,
            ),
        )
        for tool_name, tool_description, tool in writes:
            apps.tool(
                resource_uri=APP_URI,
                visibility=APP_ONLY,
                name=tool_name,
                description=tool_description + " Only for the Gandi app.",
                annotations=WRITE,
            )(tool)

    async def app_mail_mailboxes(
        self,
        domain: MailDomainParameter,
        ctx: Context[Any, Any],
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """List the mailboxes of a mail domain for the App."""
        return await self._read(
            ctx,
            lambda: self._reads.mailboxes(account, domain, page, per_page),
            account,
            (page, per_page),
        )

    async def app_mail_mailbox(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Show a mailbox for the App."""
        return await self._read(ctx, lambda: self._reads.mailbox(account, domain, mailbox), account)

    async def app_mail_forwards(
        self,
        domain: MailDomainParameter,
        ctx: Context[Any, Any],
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """List the mail forwards of a mail domain for the App."""
        return await self._read(
            ctx,
            lambda: self._reads.forwards(account, domain, page, per_page),
            account,
            (page, per_page),
        )

    async def app_mail_mailbox_create(
        self,
        domain: MailDomainParameter,
        mailbox_type: MailboxTypeParameter,
        local_part: LocalPartParameter,
        password: PasswordParameter,
        ctx: Context[Any, Any],
        *,
        aliases: ListParameter | None = None,
        duration_months: MonthsParameter = 12,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Create a mailbox from the App."""
        return await self._write(
            ctx,
            lambda: self._writes.mailbox_create_given(
                account,
                domain,
                mailbox_type=mailbox_type,
                duration_months=duration_months,
                local_part=local_part,
                password=password,
                aliases=aliases or [],
            ),
            account,
        )

    async def app_mail_mailbox_aliases_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        aliases: ListParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Replace the aliases of a mailbox from the App."""
        return await self._write(
            ctx, lambda: self._writes.mailbox_aliases(account, domain, mailbox, aliases), account
        )

    async def app_mail_mailbox_responder_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        activated: Annotated[bool, Field(description="Whether the responder is on.")],
        ctx: Context[Any, Any],
        *,
        message: MessageParameter = None,
        starts_at: DateParameter = None,
        ends_at: DateParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Set the responder of a mailbox from the App."""
        return await self._write(
            ctx,
            lambda: self._writes.mailbox_responder(
                account,
                domain,
                mailbox,
                activated=activated,
                starts_at=starts_at,
                ends_at=ends_at,
                # An empty message is refused when turning it on; none is sent to turn it off.
                message=(message or "") if activated else None,
            ),
            account,
        )

    async def app_mail_mailbox_password_set(
        self,
        domain: MailDomainParameter,
        mailbox: MailboxReferenceParameter,
        password: PasswordParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Change the password of a mailbox from the App."""
        return await self._write(
            ctx, lambda: self._writes.mailbox_password(account, domain, mailbox, password), account
        )

    async def app_mail_forward_create(
        self,
        domain: MailDomainParameter,
        source: LocalPartParameter,
        destinations: ListParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Create a mail forward from the App."""
        return await self._write(
            ctx,
            lambda: self._writes.forward_create_given(account, domain, source, destinations),
            account,
        )

    async def app_mail_forward_update(
        self,
        domain: MailDomainParameter,
        mail_forward: MailForwardReferenceParameter,
        destinations: ListParameter,
        ctx: Context[Any, Any],
        *,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Replace the destinations of a mail forward from the App."""
        return await self._write(
            ctx,
            lambda: self._writes.forward_update(account, domain, mail_forward, destinations),
            account,
        )

    async def _write(
        self,
        ctx: Context[Any, Any],
        operation: Callable[[], Awaitable[Operation]],
        account: str | None,
    ) -> dict[str, Any]:
        if not client_supports_apps(ctx):

            async def refused() -> dict[str, Any]:
                raise AppOnlyToolError

            return await self._accounts.guard(refused)
        return await self._runner.write_operation(ctx, operation, account)

    async def _read(
        self,
        ctx: Context[Any, Any],
        operation: Callable[[], Awaitable[Operation]],
        account: str | None,
        page: tuple[int, int] | None = None,
    ) -> dict[str, Any]:
        if not client_supports_apps(ctx):

            async def refused() -> dict[str, Any]:
                raise AppOnlyToolError

            return await self._accounts.guard(refused)
        return await self._runner.read_operation(ctx, operation, account, page=page)
