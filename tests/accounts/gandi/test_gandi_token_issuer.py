# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

from datetime import UTC, datetime, timedelta, timezone

import pytest

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.exceptions import TokenRenewalError
from gandi_mcp.accounts.gandi.gandi_token_issuer import GandiTokenIssuer
from gandi_mcp.gandi.exceptions import GandiPermissionError
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from tests.doubles.fake_gandi_client import FakeGandiClient

pytestmark = pytest.mark.anyio
PREVIOUS = PersonalAccessToken("example-original-token")
RENEWED = PersonalAccessToken("example-renewed-token")
FUTURE = "2099-01-01T00:00:00+00:00"


async def test_renews_without_an_explicit_expiry_and_normalizes_the_response() -> None:
    expiry = datetime.now(timezone(timedelta(hours=2))) + timedelta(days=7)
    gandi = FakeGandiClient(
        [GandiResponse(201, {"access_token": RENEWED.reveal(), "expires_at": expiry.isoformat()})]
    )

    token, returned = await GandiTokenIssuer(gandi).renew(Environment.SANDBOX, PREVIOUS, None)

    assert token == RENEWED
    assert returned == expiry
    assert returned.tzinfo is UTC
    (call,) = gandi.calls
    assert (call.environment, call.token, call.method, call.path, call.body) == (
        Environment.SANDBOX,
        PREVIOUS,
        "POST",
        ("organization", "access-tokens"),
        {},
    )


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {"access_token": RENEWED.reveal()},
        {"access_token": "invalid token", "expires_at": FUTURE},
        {"access_token": RENEWED.reveal(), "expires_at": "2000-01-01T00:00:00Z"},
        {"access_token": RENEWED.reveal(), "expires_at": "2099-01-01T00:00:00"},
        {"access_token": RENEWED.reveal(), "expires_at": "invalid-date"},
        {
            "access_token": RENEWED.reveal(),
            "expires_at": "2099-01-01T00:00:00.0000000000000000+00:00",
        },
    ],
)
async def test_refuses_invalid_renewal_responses_without_echoing_the_token(
    payload: JsonValue,
) -> None:
    gandi = FakeGandiClient([GandiResponse(201, payload)])

    with pytest.raises(TokenRenewalError) as error:
        await GandiTokenIssuer(gandi).renew(Environment.SANDBOX, PREVIOUS, None)

    assert RENEWED.reveal() not in str(error.value)


async def test_preserves_the_gandi_error_kind_and_drops_free_text_details() -> None:
    gandi = FakeGandiClient([GandiPermissionError("refused", details=("private detail",))])

    with pytest.raises(GandiPermissionError) as error:
        await GandiTokenIssuer(gandi).renew(Environment.SANDBOX, PREVIOUS, None)

    assert error.value.details == ()
