# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Unit tests of the names the certificate downloader writes to."""

from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.operations.certificate.certificate_download import default_stem, intermediate_name

ID = "8f1f4c5a-3e1b-4f6b-9e1d-1b2c3d4e5f60"


def test_default_names_and_intermediate_names_are_checked() -> None:
    certificate = CertificateId(ID)

    assert default_stem("www.example.com", certificate) == "certificates/www.example.com"
    assert default_stem(None, certificate) == f"certificates/{ID}"
    assert intermediate_name("sectigo-dv.pem") == "sectigo-dv.pem"
    for bad in ("../x.pem", "a/b", "", ".hidden", 3, "a..b"):
        assert intermediate_name(bad) is None
