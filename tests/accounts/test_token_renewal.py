# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify renewal through the account service and the Gandi token adapters."""

from datetime import UTC, datetime, timedelta

import pytest

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.exceptions import TokenIdentityMismatchError, TokenRenewalError
from gandi_mcp.accounts.gandi.gandi_token_issuer import GandiTokenIssuer
from gandi_mcp.accounts.gandi.gandi_token_verifier import GandiTokenVerifier
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.in_memory_preferences_store import InMemoryPreferencesStore
from tests.doubles.in_memory_secret_store import InMemorySecretStore

pytestmark = pytest.mark.anyio
ORIGINAL = PersonalAccessToken("example-original-token")
RENEWED = PersonalAccessToken("example-renewed-token")


@pytest.mark.parametrize("outcome", ["renewed", "wrong_user", "missing_token"])
async def test_renewal_keeps_the_previous_token_until_identity_matches(outcome: str) -> None:
    expiry = datetime.now(UTC) + timedelta(days=10)
    original_identity = GandiResponse(200, {"id": "user-a", "username": "alice"})
    issued = (
        GandiResponse(201, {"message": "Created"})
        if outcome == "missing_token"
        else GandiResponse(
            200, {"access_token": RENEWED.reveal(), "expires_at": expiry.isoformat()}
        )
    )
    # A matching display name cannot substitute for a matching identity.
    checked = GandiResponse(
        200, {"id": "user-b" if outcome == "wrong_user" else "user-a", "username": "alice"}
    )
    gandi = FakeGandiClient([original_identity, original_identity, issued, checked])
    secrets = InMemorySecretStore()
    accounts = AccountService(
        InMemoryPreferencesStore(), secrets, GandiTokenVerifier(gandi), GandiTokenIssuer(gandi)
    )
    name = AccountName("Tests")
    await accounts.add(AccountDraft(name, Environment.SANDBOX, read_only=True), ORIGINAL)
    account = await accounts.resolve(name)

    if outcome == "renewed":
        assert await accounts.renew_token(name, expiry, account.reference) == expiry
        assert await secrets.get(account.secret_key) == RENEWED
        assert gandi.calls[3].token == RENEWED
    else:
        error = TokenIdentityMismatchError if outcome == "wrong_user" else TokenRenewalError
        with pytest.raises(error):
            await accounts.renew_token(name, expiry, account.reference)
        assert await secrets.get(account.secret_key) == ORIGINAL

    assert gandi.calls[2].path == ("organization", "access-tokens")
    assert gandi.calls[2].body == {"expires_at": expiry.isoformat()}
    assert gandi.calls[2].token == ORIGINAL
