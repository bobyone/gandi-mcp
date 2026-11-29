# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of a change of the automatic renewal."""

import pytest

from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.exceptions import InvalidMailInputError


def test_turning_it_on_needs_a_duration_of_one_or_twelve_months() -> None:
    assert AutorenewChange(True, 1).duration == 1
    assert AutorenewChange(False).duration == 12
    for wrong in ((True, None), (True, 6), (False, 24)):
        with pytest.raises(InvalidMailInputError):
            AutorenewChange(*wrong)
