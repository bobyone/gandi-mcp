# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of a way to ask the user for a confirmation."""

from abc import ABC, abstractmethod

from gandi_mcp.confirmation.confirmation_context import ConfirmationContext
from gandi_mcp.confirmation.confirmation_decision import ConfirmationDecision
from gandi_mcp.confirmation.confirmation_request import ConfirmationRequest


class ConfirmationChannel(ABC):
    """One link of the chain of confirmation channels."""

    @property
    def collects_secrets(self) -> bool:
        """Whether the user can type a secret on this channel, outside the model.

        MCP form elicitation must not ask for sensitive data, so channels do not by
        default.
        """
        return False

    @property
    def collects_private_inputs(self) -> bool:
        """Whether the user can type private inputs on this channel, outside the model.

        Nothing guarantees that an MCP client keeps an elicitation answer from the
        model, so channels do not by default (ADR 17).
        """
        return False

    @abstractmethod
    def available(self, context: ConfirmationContext) -> bool:
        """Whether this channel can reach the user for this call."""

    @abstractmethod
    async def confirm(
        self, request: ConfirmationRequest, context: ConfirmationContext
    ) -> ConfirmationDecision:
        """Ask the user.

        Raises:
            ConfirmationRefusedError: if the user refused.
            ConfirmationUnavailableError: if the user could not be reached after all.
        """
