# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the filter keeping certificate contacts and PEM texts from the model."""

from gandi_mcp.content.certificate_redactor import HIDDEN, WITHHELD, CertificateRedactor
from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.gandi.gandi_response import JsonValue

CERTIFICATE: JsonValue = {
    "id": "c-1",
    "cn": "example.com",
    "contact": {"given": "Ada", "family": "Lovelace", "email": "ada@example.com"},
    "ida": {"email": "ada@example.com", "tel": "+33.1"},
    "joi": {"country": "FR"},
    "owner": "Ada Lovelace",
    "middleman": {},
    "assumed_name": "",
    "cert": "-----BEGIN CERTIFICATE-----\nMII...",
    "csr": "-----BEGIN CERTIFICATE REQUEST-----\nMII...",
    "trustlogo_token": {"token": "secret"},
    "package": {"name": "cert_std_1_0_0"},
}


def test_contacts_are_hidden_and_pem_texts_withheld_at_any_depth() -> None:
    redactor = CertificateRedactor()

    result = redactor.filter([CERTIFICATE], Disclosure(include_contact_details=True))

    assert result == [
        {
            "id": "c-1",
            "cn": "example.com",
            "contact": HIDDEN,
            "ida": HIDDEN,
            "joi": HIDDEN,
            "owner": HIDDEN,
            "middleman": {},
            "assumed_name": "",
            "cert": WITHHELD,
            "csr": WITHHELD,
            "trustlogo_token": WITHHELD,
            "package": {"name": "cert_std_1_0_0"},
        }
    ]
    assert isinstance(CERTIFICATE, dict)
    assert CERTIFICATE["owner"] == "Ada Lovelace"
    assert redactor.filter("text", Disclosure()) == "text"
