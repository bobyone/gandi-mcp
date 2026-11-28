# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the check of what the user typed with a confirmation (ADR 17)."""

import pytest

from gandi_mcp.confirmation.confirmation_decision import ConfirmationDecision
from gandi_mcp.confirmation.exceptions import (
    InvalidPrivateInputError,
    PrivateInputMissingError,
    SecretInputMissingError,
)
from gandi_mcp.confirmation.private.private_list_input import PrivateListInput
from gandi_mcp.confirmation.private.private_text_input import PrivateTextInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.i18n.message import Message
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.operations.typed_answer import typed_answer
from gandi_mcp.secrets.secret_value import SecretValue
from tests.doubles.scripted_operation import ScriptedOperation

ADDRESS = PrivateTextInput(label=Message("Address"), max_length=254, key="address")
ALIASES = PrivateListInput(label=Message("Aliases"), max_length=999, key="aliases", required=False)
ADA = PrivateValue("ada@example.com", 254)


def operation(**kwargs: object) -> ScriptedOperation:
    return ScriptedOperation(OperationCategory.WRITE, private=(ADDRESS, ALIASES), **kwargs)  # type: ignore[arg-type]


def test_the_answer_carries_what_was_typed_and_chosen() -> None:
    decision = ConfirmationDecision.accept(SecretValue("Pass-123"), True, {"address": ADA})

    answer = typed_answer(operation(secret_label=Message("Password")), decision)

    assert answer.secret == SecretValue("Pass-123")
    assert answer.option_chosen
    assert answer.private_values == {"address": ADA}


@pytest.mark.parametrize(
    ("decision", "error"),
    [
        (ConfirmationDecision.accept(private_values={"address": ADA}), SecretInputMissingError),
        (ConfirmationDecision.accept(SecretValue("Pass-123")), PrivateInputMissingError),
    ],
)
def test_missing_values_are_refused(decision: ConfirmationDecision, error: type[Exception]) -> None:
    with pytest.raises(error):
        typed_answer(operation(secret_label=Message("Password")), decision)


def test_values_the_operation_refuses_are_refused() -> None:
    with pytest.raises(InvalidPrivateInputError):
        typed_answer(
            operation(refused_value="ada@example.com"),
            ConfirmationDecision.accept(private_values={"address": ADA}),
        )


def test_the_typed_texts_keep_the_secret_apart() -> None:
    aliases = PrivateValue("a@example.com\nb@example.com", 999, multiline=True)
    answer = ConfirmationAnswer(
        SecretValue("Pass-123"), private_values={"address": ADA, "aliases": aliases}
    )

    assert answer.secret_texts() == ("Pass-123",)
    assert answer.private_texts() == (
        "ada@example.com",
        "a@example.com\nb@example.com",
        "a@example.com",
        "b@example.com",
    )
    assert ConfirmationAnswer().secret_texts() == ()
    assert ConfirmationAnswer().private_texts() == ()
