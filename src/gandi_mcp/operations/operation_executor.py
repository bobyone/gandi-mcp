# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run operations with the transverse rules: account, read-only, confirmation, token."""

import logging

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.exceptions import ReadOnlyAccountError
from gandi_mcp.confirmation.confirmation_context import ConfirmationContext
from gandi_mcp.confirmation.confirmation_decision import ConfirmationDecision
from gandi_mcp.confirmation.confirmation_request import ConfirmationRequest
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.gandi.exceptions import GandiError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import SEE_OTHER
from gandi_mcp.operations.dry_run import dry_run_details
from gandi_mcp.operations.exceptions import DryRunRejectedError
from gandi_mcp.operations.operation import Operation
from gandi_mcp.operations.secret_echo import scrubbed, without_details
from gandi_mcp.operations.typed_answer import typed_answer
from gandi_mcp.operations.untrusted_result import UntrustedResult
from gandi_mcp.operations.write_access import still_writable
from gandi_mcp.secrets.secret_store import SecretStore

logger = logging.getLogger(__name__)


class OperationExecutor:
    """Apply the rules every operation follows, then call Gandi.

    1. Resolve the account (named, otherwise the default one).
    2. Refuse a write operation on a read-only account.
    3. Ask for confirmation before a destructive or billable operation, or one
       requiring private confirmation or values typed by the user (ADR 11, ADR 17).
       Bind it to the operation, its parameters, the account identity and its
       environment. On a first call, a confirmed
       operation first reads what its description needs (``prepare``), then is
       checked with a Gandi dry run when it offers one; its option, if any, is
       offered with the confirmation (ADR 14).
    4. Read the token and call Gandi in the account environment.
    5. Return the data, marked as untrusted.
    """

    def __init__(
        self,
        accounts: AccountService,
        secrets: SecretStore,
        client: GandiClient,
        confirmation: ConfirmationService,
    ) -> None:
        self._accounts = accounts
        self._secrets = secrets
        self._client = client
        self._confirmation = confirmation

    async def run(
        self,
        operation: Operation,
        account_name: AccountName | None,
        context: ConfirmationContext,
        confirmation_id: str | None = None,
    ) -> UntrustedResult | ConfirmationDecision:
        """Run the operation, or return a pending confirmation to resume later.

        Raises:
            NoAccountError, AccountNotFoundError, ReadOnlyAccountError,
            ConfirmationError, SecretStoreError, GandiError.
        """
        account = await self._accounts.resolve(account_name)
        if operation.category.is_write and account.read_only:
            raise ReadOnlyAccountError(f"the account {account.name} is read-only")
        inputs = operation.inputs()
        answer = None
        if operation.needs_confirmation or inputs:
            if confirmation_id is None:
                await self._prepare(operation, account.environment, account.secret_key)
                inputs = operation.inputs()
            request = ConfirmationRequest(
                f"{operation.subject()}@{account.reference.fingerprint()}",
                operation.category,
                operation.describe(),
                account.name,
                account.environment,
                inputs,
                operation.confirmation_option(),
                operation.validate_inputs,
                operation.private_description,
            )
            decision = await self._confirmation.confirm(request, context, confirmation_id)
            if not decision.accepted:
                return decision
            answer = typed_answer(operation, decision)
        secrets = answer.secret_texts() if answer is not None else ()
        private = answer.private_texts() if answer is not None else ()
        typed = bool(secrets or private)
        if operation.category.is_write:
            account = await still_writable(self._accounts, account)
        token = await self._secrets.get(account.secret_key)
        # Checked again last, right before the request (the keyring read may wait).
        if operation.category.is_write:
            account = await still_writable(self._accounts, account)
        try:
            response = await operation.execute(self._client, account.environment, token, answer)
        except GandiError as error:
            if typed:
                raise without_details(error) from None
            raise
        data = scrubbed(response.data, private, secrets) if typed else response.data
        logger.info("operation %s done (%s)", operation.name, account.environment.value)
        return UntrustedResult(
            data,
            response.total_count,
            response.filtered_count,
            completed=response.status == SEE_OTHER,
            status=response.status,
        )

    async def _prepare(self, operation: Operation, environment: Environment, key: str) -> None:
        """Read what the confirmation describes, then run the dry run, if any."""
        token = await self._secrets.get(key)
        await operation.prepare(self._client, environment, token)
        checked = await operation.check(self._client, environment, token)
        details = dry_run_details(checked) if checked is not None else None
        if details is not None:
            raise DryRunRejectedError("Gandi refused the operation when checking it", details)
