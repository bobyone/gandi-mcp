# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of what the user gave with an accepted confirmation."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.secrets.secret_value import SecretValue


@dataclass(frozen=True)
class ConfirmationAnswer:
    """Passed to :meth:`Operation.execute` once the user accepted (ADR 14, ADR 18).

    Attributes:
        secret: The secret typed with the confirmation, when one was asked (ADR 11).
        option_chosen: Whether the user checked the confirmation option, when one
            was offered.
        private_values: The private inputs typed with the confirmation, by key; an
            optional input left empty is absent (ADR 18).
    """

    secret: SecretValue | None = field(default=None, repr=False)
    option_chosen: bool = False
    private_values: Mapping[str, PrivateValue] = field(default_factory=dict, repr=False)

    def typed_texts(self) -> tuple[str, ...]:
        """Everything the user typed, to keep it out of what goes back to the model."""
        texts = [self.secret.reveal()] if self.secret is not None else []
        for value in self.private_values.values():
            texts.append(value.reveal())
            texts.extend(value.lines())
        return tuple(dict.fromkeys(texts))
