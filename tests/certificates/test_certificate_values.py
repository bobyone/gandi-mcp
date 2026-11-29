# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the certificate value objects."""

import pytest

from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import CertificateName, certificate_names
from gandi_mcp.certificates.certificate_status import CertificateStatus
from gandi_mcp.certificates.csr import MAX_BYTES, Csr
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError, InvalidCsrError
from gandi_mcp.certificates.package_name import PackageName

CSR = "-----BEGIN CERTIFICATE REQUEST-----\nMIIBYjCB\nzA==\n-----END CERTIFICATE REQUEST-----"


def test_a_certificate_id_is_a_canonical_uuid() -> None:
    assert CertificateId(" 8F1F4C5A-3E1B-4F6B-9E1D-1B2C3D4E5F60 ").value == (
        "8f1f4c5a-3e1b-4f6b-9e1d-1b2c3d4e5f60"
    )
    assert str(CertificateId("8f1f4c5a3e1b4f6b9e1d1b2c3d4e5f60")).count("-") == 4
    with pytest.raises(InvalidCertificateInputError):
        CertificateId("../crt")


def test_a_package_name_is_lower_case_letters_digits_and_underscores() -> None:
    assert str(PackageName(" Cert_STD_1_0_0 ")) == "cert_std_1_0_0"
    for bad in ("", "cert-std", "x" * 65, "cert std"):
        with pytest.raises(InvalidCertificateInputError):
            PackageName(bad)


def test_dcv_methods_and_statuses_are_parsed() -> None:
    assert DcvMethod.parse(" DNS ") is DcvMethod.DNS
    assert CertificateStatus.parse("Replaced_Rev") is CertificateStatus.REPLACED_REVOKED
    with pytest.raises(InvalidCertificateInputError):
        DcvMethod.parse("fax")
    with pytest.raises(InvalidCertificateInputError):
        CertificateStatus.parse("lost")


def test_names_are_ascii_distinct_and_may_be_wildcards() -> None:
    names = certificate_names(["*.Bücher.de", "www.example.com", "WWW.example.com."])

    assert [name.value for name in names] == ["*.xn--bcher-kva.de", "www.example.com"]
    assert names[0].wildcard
    assert not names[1].wildcard
    assert str(names[1]) == "www.example.com"
    for bad in ("localhost", "*.*.example.com", "a b.example.com", "*"):
        with pytest.raises(InvalidCertificateInputError):
            CertificateName(bad)
    with pytest.raises(InvalidCertificateInputError):
        certificate_names([f"n{index}.example.com" for index in range(101)])


def test_a_csr_is_one_pem_request_kept_out_of_its_representation() -> None:
    csr = Csr(f"\n{CSR}\n\n")

    assert csr.pem == CSR + "\n"
    assert "MIIB" not in repr(csr)
    assert Csr(CSR.replace("CERTIFICATE REQUEST", "NEW CERTIFICATE REQUEST")).pem


@pytest.mark.parametrize(
    "text",
    [
        "",
        "-----BEGIN PRIVATE KEY-----\nMIIB\n-----END PRIVATE KEY-----",
        CSR + "\n" + CSR,
        CSR.replace("zA==", "z A=="),
        CSR.replace("MIIBYjCB", "M" * MAX_BYTES),
    ],
)
def test_anything_else_is_refused(text: str) -> None:
    with pytest.raises(InvalidCsrError):
        Csr(text)
