# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the billing notion."""


class BillingError(Exception):
    """Base class of the billing errors."""


class InvalidBillingInputError(BillingError):
    """A value given to read the billing is out of its bounds or format."""
