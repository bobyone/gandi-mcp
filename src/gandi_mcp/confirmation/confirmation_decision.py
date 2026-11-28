# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of the outcome of a confirmation request."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.secrets.secret_value import SecretValue


@dataclass(frozen=True)
class ConfirmationDecision:
    """Either accepted now, or pending on a local page.

    A refused or expired confirmation is an exception, never a decision.

    Attributes:
        accepted: Whether the operation may run now.
        confirmation_id: Identifier of the pending confirmation, to give back once the
            user has answered on the page; ``None`` when accepted.
        secret: The secret typed with an accepted confirmation, when one was asked.
        option_chosen: Whether the user checked the option of an accepted
            confirmation; ``False`` when none was offered.
        private_values: The private inputs typed with an accepted confirmation, by
            key; an optional input left empty is absent (ADR 17).
    """

    accepted: bool
    confirmation_id: str | None = None
    secret: SecretValue | None = field(default=None, repr=False)
    option_chosen: bool = False
    private_values: Mapping[str, PrivateValue] = field(default_factory=dict, repr=False)

    @classmethod
    def accept(
        cls,
        secret: SecretValue | None = None,
        option_chosen: bool = False,
        private_values: Mapping[str, PrivateValue] | None = None,
    ) -> "ConfirmationDecision":
        """The operation may run now, with what the user typed and chose, if anything."""
        return cls(
            accepted=True,
            secret=secret,
            option_chosen=option_chosen,
            private_values=dict(private_values or {}),
        )

    @classmethod
    def pending(cls, confirmation_id: str) -> "ConfirmationDecision":
        """The user answers on a local page; call again with this identifier."""
        return cls(accepted=False, confirmation_id=confirmation_id)
