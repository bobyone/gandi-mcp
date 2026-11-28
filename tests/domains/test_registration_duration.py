# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the duration value."""

import pytest

from gandi_mcp.domains.exceptions import InvalidDomainInputError
from gandi_mcp.domains.registration_duration import RegistrationDuration


@pytest.mark.parametrize("years", [0, 11, True])
def test_invalid_durations(years: int) -> None:
    with pytest.raises(InvalidDomainInputError):
        RegistrationDuration(years)


def test_valid_duration() -> None:
    assert RegistrationDuration(10).years == 10
