# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a private input: a value typed with a confirmation, outside the model."""

import re
from abc import abstractmethod
from dataclasses import dataclass

from gandi_mcp.confirmation.confirmation_input import ConfirmationInput

MAX_PRIVATE_LENGTH = 16_384
KEY = re.compile(r"[a-z][a-z0-9_]{0,31}")


@dataclass(frozen=True, kw_only=True)
class PrivateInput(ConfirmationInput):
    """A value that is not a secret but never reaches the model (ADR 17).

    For example an email address, a list of addresses or a message.

    Attributes:
        key: Identifier of the value among the inputs of a confirmation.
        required: Whether the user must type a value to confirm.
    """

    key: str
    required: bool = True

    def __post_init__(self) -> None:
        if KEY.fullmatch(self.key) is None:
            raise ValueError("key is 1 to 32 lower-case letters, digits or underscores")
        if not 1 <= self.max_length <= MAX_PRIVATE_LENGTH:
            raise ValueError(f"max_length is between 1 and {MAX_PRIVATE_LENGTH}")

    @property
    def is_secret(self) -> bool:
        return False

    @property
    @abstractmethod
    def multiline(self) -> bool:
        """Whether the value may hold several lines."""
