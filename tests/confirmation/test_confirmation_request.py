# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the confirmation request and its inputs (ADR 11, ADR 17)."""

from collections.abc import Mapping, Sequence

import pytest

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.confirmation_request import MAX_INPUTS, ConfirmationRequest
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.confirmation.secret_input import SecretInput
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

SECRET = SecretInput(Message("Password"))


def text(key: str) -> PrivateTextInput:
    return PrivateTextInput(label=Message(key), max_length=64, key=key)


def request(*inputs: ConfirmationInput, **kwargs: object) -> ConfirmationRequest:
    return ConfirmationRequest(
        "mail.create:example.com",
        OperationCategory.WRITE,
        LocalizedText(Message("create")),
        AccountName("Pro"),
        Environment.SANDBOX,
        inputs,
        **kwargs,  # type: ignore[arg-type]
    )


def test_the_secret_and_the_private_inputs_are_told_apart() -> None:
    address, alias = text("address"), text("alias")

    asked = request(address, SECRET, alias)

    assert asked.secret_input == SECRET
    assert asked.private_inputs == (address, alias)
    assert request().secret_input is None
    assert request().private_inputs == ()


@pytest.mark.parametrize(
    ("inputs", "match"),
    [
        ((SECRET, SecretInput(Message("Other"))), "one secret"),
        ((text("address"), text("address")), "distinct keys"),
        (tuple(text(f"k{index}") for index in range(MAX_INPUTS + 1)), "at most"),
    ],
)
def test_invalid_inputs_are_refused(inputs: tuple[ConfirmationInput, ...], match: str) -> None:
    with pytest.raises(ValueError, match=match):
        request(*inputs)


def test_an_unknown_kind_of_input_is_refused() -> None:
    class Odd(ConfirmationInput):
        @property
        def is_secret(self) -> bool:
            return False

    with pytest.raises(ValueError, match="either"):
        request(Odd(Message("odd"), 5))


def test_the_problems_come_from_the_validator() -> None:
    def validator(
        secret: SecretValue | None, values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        return () if "address" in values else (LocalizedText(Message("missing")),)

    checked = request(text("address"), validator=validator)
    value = {"address": PrivateValue("ada@example.com", 64)}

    assert checked.problems(None, value) == ()
    assert checked.problems(None, {}) == (LocalizedText(Message("missing")),)
    assert request().problems(None, {}) == ()
    assert checked == request(text("address"))
    assert "validator" not in repr(checked)
