# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of a change of the responder."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from gandi_mcp.mail.changes.responder_change import ResponderChange, moment
from gandi_mcp.mail.exceptions import InvalidResponderError


def test_dates_are_read_in_utc_when_no_offset_is_given() -> None:
    assert moment("2026-12-01T08:00") == datetime(2026, 12, 1, 8, tzinfo=UTC)
    assert moment("2026-12-01T08:00+01:00") == datetime(
        2026, 12, 1, 8, tzinfo=timezone(timedelta(hours=1))
    )
    assert moment(None) is None
    assert moment("  ") is None
    for wrong in ("tomorrow", "2026-13-01", "2" * 65):
        with pytest.raises(InvalidResponderError):
            moment(wrong)


def test_a_responder_on_has_a_message_and_ends_after_it_starts() -> None:
    start = datetime(2026, 12, 1, tzinfo=UTC)
    assert ResponderChange(True, "Away", start, start + timedelta(days=1)).activated
    assert not ResponderChange(False).activated
    for wrong in (
        (True, None, None, None),
        (True, "  ", None, None),
        (True, "Away", start, start),
        (False, "x" * 16_385, None, None),
    ):
        with pytest.raises(InvalidResponderError):
            ResponderChange(*wrong)


def test_the_message_is_kept_out_of_the_representation() -> None:
    assert "Away" not in repr(ResponderChange(True, "Away"))
