# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Abstraction of what to price."""

from abc import ABC, abstractmethod

from gandi_mcp.accounts.organization_id import OrganizationId


class QuoteRequest(ABC):
    """A billable operation to price, for the organization that would pay.

    Each kind of product (a domain process, a mail product...) specializes it, and
    a quote provider prices the kinds it knows (ADR 18).
    """

    @property
    @abstractmethod
    def paying_organization(self) -> OrganizationId | None:
        """The organization that would pay, ``None`` for the default one."""
