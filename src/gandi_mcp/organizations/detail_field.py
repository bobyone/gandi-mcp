# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Private details accepted by the Gandi Organization API."""

import re
from enum import StrEnum

from gandi_mcp.i18n.message import N_

COUNTRY_CODE = re.compile(r"[A-Z]{2}", re.ASCII)
STATE_CODE = re.compile(r"[A-Z]{2}-[A-Z0-9]{1,3}", re.ASCII)
PHONE = re.compile(r"\+[1-9][0-9]{0,2}\.[0-9]{1,14}", re.ASCII)
SIREN = re.compile(r"[0-9]{9}", re.ASCII)
VAT_NUMBER = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .-]{0,31}", re.ASCII)
EMAIL = re.compile(r"[^\s@<>]+@[^\s@<>.]+(?:\.[^\s@<>.]+)+")


class DetailField(StrEnum):
    """The set of fields a user can type on the local confirmation page."""

    FIRSTNAME = "firstname"
    LASTNAME = "lastname"
    NAME = "name"
    LEGAL_NAME = "orgname"
    EMAIL = "email"
    PHONE = "phone"
    FAX = "fax"
    STREET = "streetaddr"
    STREET_EXTRA = "streetaddr2"
    CITY = "city"
    ZIP = "zip"
    STATE = "state"
    SIREN = "siren"
    VAT_NUMBER = "vat_number"
    REFERENCE = "reference"


LABELS = {
    DetailField.FIRSTNAME: N_("First name"),
    DetailField.LASTNAME: N_("Last name"),
    DetailField.NAME: N_("Organization name"),
    DetailField.LEGAL_NAME: N_("Legal name"),
    DetailField.EMAIL: N_("Email address"),
    DetailField.PHONE: N_("Phone number (+33.123456789)"),
    DetailField.FAX: N_("Fax number (+33.123456789)"),
    DetailField.STREET: N_("Street address"),
    DetailField.STREET_EXTRA: N_("Additional address information"),
    DetailField.CITY: N_("City"),
    DetailField.ZIP: N_("Postal code"),
    DetailField.STATE: N_("State or province code (e.g. FR-IDF)"),
    DetailField.SIREN: N_("SIREN"),
    DetailField.VAT_NUMBER: N_("VAT number"),
    DetailField.REFERENCE: N_("Billing reference"),
}

LIMITS = {
    DetailField.EMAIL: 254,
    DetailField.PHONE: 17,
    DetailField.FAX: 17,
    DetailField.ZIP: 32,
    DetailField.STATE: 6,
    DetailField.SIREN: 9,
    DetailField.VAT_NUMBER: 32,
}

FORMATS = {
    DetailField.EMAIL: EMAIL,
    DetailField.PHONE: PHONE,
    DetailField.FAX: PHONE,
    DetailField.STATE: STATE_CODE,
    DetailField.SIREN: SIREN,
    DetailField.VAT_NUMBER: VAT_NUMBER,
}

REQUIRED_CONTACT = (
    DetailField.FIRSTNAME,
    DetailField.LASTNAME,
    DetailField.EMAIL,
    DetailField.PHONE,
    DetailField.STREET,
    DetailField.CITY,
)

OPTIONAL_CONTACT = (
    DetailField.FAX,
    DetailField.STREET_EXTRA,
    DetailField.ZIP,
    DetailField.STATE,
    DetailField.REFERENCE,
)
