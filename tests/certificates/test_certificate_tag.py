# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the certificate tags."""

import pytest

from gandi_mcp.certificates.certificate_tag import CertificateTag, certificate_tags
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError


def test_tags_are_trimmed_distinct_and_bounded() -> None:
    assert certificate_tags([" web  server ", "web server", "prod"]) == ["web server", "prod"]
    assert CertificateTag("x" * 100).value == "x" * 100
    for bad in ("", "  ", "x" * 101, "a\u0007b"):
        with pytest.raises(InvalidCertificateInputError):
            CertificateTag(bad)
    with pytest.raises(InvalidCertificateInputError):
        certificate_tags([f"t{index}" for index in range(101)])
