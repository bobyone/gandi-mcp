# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""What the user typed with an accepted confirmation, checked for the operation."""

from gandi_mcp.confirmation.confirmation_decision import ConfirmationDecision
from gandi_mcp.confirmation.exceptions import (
    InvalidPrivateInputError,
    PrivateInputMissingError,
    SecretInputMissingError,
)
from gandi_mcp.confirmation.private.private_input import PrivateInput
from gandi_mcp.confirmation.secret_input import SecretInput
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.operation import Operation


def typed_answer(operation: Operation, decision: ConfirmationDecision) -> ConfirmationAnswer:
    """The answer to hand to the operation, once its inputs are all there and suit it.

    The local page already asked again for unsuitable values; they are checked once
    more here, whatever the channel (ADR 18).

    Raises:
        SecretInputMissingError: if the secret asked for is missing.
        PrivateInputMissingError: if a required private input is missing.
        InvalidPrivateInputError: if the operation refuses the typed values.
    """
    inputs = operation.inputs()
    if any(isinstance(item, SecretInput) for item in inputs) and decision.secret is None:
        raise SecretInputMissingError(f"{operation.name} needs a secret")
    if any(
        isinstance(item, PrivateInput) and item.required and item.key not in decision.private_values
        for item in inputs
    ):
        raise PrivateInputMissingError(f"{operation.name} needs a private input")
    if operation.validate_inputs(decision.secret, decision.private_values):
        raise InvalidPrivateInputError(f"{operation.name} refused the typed values")
    return ConfirmationAnswer(decision.secret, decision.option_chosen, decision.private_values)
