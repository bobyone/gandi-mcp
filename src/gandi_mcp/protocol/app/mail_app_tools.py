# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""MCP App tools of the "Mailboxes" screen: the reads with the addresses (ADR 20)."""

from collections.abc import Awaitable, Callable
from typing import Any

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context
from mcp_types import ToolAnnotations

from gandi_mcp.operations.mail.mail_read_factory import MailReadFactory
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
    MailDomainParameter,
)

READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=True)


class MailAppTools(AppModule):
    """``app_mail_mailboxes``, ``app_mail_mailbox`` and ``app_mail_forwards``.

    They show the addresses, the aliases, the forward destinations and the
    responder message, which the model tools never show. A result of a call made by
    the App never reaches the model (ADR 12); the tools are refused unless the
    client negotiated the MCP Apps extension, so that a client that does not render
    the App cannot hand those data to its model.
    """

    def __init__(
        self, runner: EndpointToolRunner, accounts: AccountsTools, reads: MailReadFactory
    ) -> None:
        """``runner`` must not hide addresses; ``reads`` must use the App view."""
        self._runner = runner
        self._accounts = accounts
        self._reads = reads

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
