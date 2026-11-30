# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a confirmation asked to the user."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.confirmation_input import ConfirmationInput
from gandi_mcp.confirmation.confirmation_option import ConfirmationOption
from gandi_mcp.confirmation.private.private_input import PrivateInput
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.confirmation.secret_input import SecretInput
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.secret_value import SecretValue

type InputValidator = Callable[
    [SecretValue | None, Mapping[str, PrivateValue]], Sequence[LocalizedText]
]
"""Check the typed values; returns the problems to show, none when they suit."""

MAX_INPUTS = 16


@dataclass(frozen=True)
class ConfirmationRequest:
    """What the user is asked to confirm.

    Attributes:
        subject: Fingerprint of the exact operation and its parameters; a given
            confirmation is only valid for the same subject.
        category: Destructive or billable.
        description: Readable description of the operation.
        account: Account the operation acts on.
        environment: Environment of that account.
        inputs: The values the user types to confirm: one secret at most (ADR 11)
            and private inputs with distinct keys (ADR 17). Only channels collecting
            them outside the model can ask for them.
        option: A yes or no choice offered with the confirmation (ADR 14), if any.
        validator: Checks the typed values before the confirmation is accepted, so
            that the page can ask again; ``None`` when any value suits.
        private_description: Whether confirmation must occur on a channel that
            collects private inputs outside the model, for example when the
            description holds an address (ADR 22).
    """

    subject: str
    category: OperationCategory
    description: LocalizedText
    account: AccountName
    environment: Environment
    inputs: tuple[ConfirmationInput, ...] = ()
    option: ConfirmationOption | None = None
    validator: InputValidator | None = field(default=None, compare=False, repr=False)
    private_description: bool = False

    def __post_init__(self) -> None:
        if len(self.inputs) > MAX_INPUTS:
            raise ValueError(f"a confirmation asks for {MAX_INPUTS} values at most")
        secrets = [item for item in self.inputs if isinstance(item, SecretInput)]
        if len(secrets) > 1:
            raise ValueError("a confirmation asks for one secret at most")
        keys = [item.key for item in self.private_inputs]
        if len(set(keys)) != len(keys):
            raise ValueError("the private inputs of a confirmation have distinct keys")
        if len(secrets) + len(keys) != len(self.inputs):
            raise ValueError("an input is either a secret or a private input")

    @property
    def secret_input(self) -> SecretInput | None:
        """The secret asked, if any."""
        return next((item for item in self.inputs if isinstance(item, SecretInput)), None)

    @property
    def private_inputs(self) -> tuple[PrivateInput, ...]:
        """The private inputs asked, in their order."""
        return tuple(item for item in self.inputs if isinstance(item, PrivateInput))

    def problems(
        self, secret: SecretValue | None, private_values: Mapping[str, PrivateValue]
    ) -> Sequence[LocalizedText]:
        """What is wrong with the typed values, according to the validator."""
        return () if self.validator is None else self.validator(secret, private_values)
