# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a value the user types together with a confirmation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from gandi_mcp.i18n.message import Message


@dataclass(frozen=True)
class ConfirmationInput(ABC):
    """A field of a confirmation, typed by the user outside the model (ADR 11, ADR 17).

    Attributes:
        label: Translatable label of the field.
        max_length: Longest accepted value, in characters.
    """

    label: Message
    max_length: int

    @property
    @abstractmethod
    def is_secret(self) -> bool:
        """Whether the value is a secret, typed in a masked field and never shown."""
