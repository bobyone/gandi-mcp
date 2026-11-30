# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate product and process names before sending them to Gandi."""

import pytest

from gandi_mcp.billing.catalogue_name import catalogue_names
from gandi_mcp.billing.exceptions import InvalidBillingInputError


def test_catalogue_names_keep_leading_dot_and_order() -> None:
    assert catalogue_names([" .com ", "cert_std_1_0_0", ".com"]) == [".com", "cert_std_1_0_0"]


@pytest.mark.parametrize("names", [[], [".."], ["internal\nline"], ["x" * 65], ["x"] * 51])
def test_invalid_names_are_rejected(names: list[str]) -> None:
    with pytest.raises(InvalidBillingInputError):
        catalogue_names(names)
