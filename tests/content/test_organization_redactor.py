# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

import pytest

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.organization_redactor import OrganizationRedactor
from gandi_mcp.gandi.gandi_response import JsonValue


@pytest.mark.parametrize("kind", ["company", "association", "publicbody"])
def test_legal_organization_names_are_kept(kind: str) -> None:
    value: JsonValue = {
        "type": kind,
        "orgname": "Example Legal Name",
        "reseller": True,
        "email": "private",
    }
    assert OrganizationRedactor().filter(value, Disclosure()) == {
        "type": kind,
        "orgname": "Example Legal Name",
        "reseller": True,
    }


@pytest.mark.parametrize("kind", ["individual", "unknown", None, ["company"]])
def test_personal_names_in_orgname_are_withheld(kind: JsonValue) -> None:
    result = OrganizationRedactor().filter(
        {"type": kind, "orgname": "Private name"}, Disclosure(include_contact_details=True)
    )
    assert result == ({"type": kind} if isinstance(kind, str) else {})


def test_nested_and_mistyped_fields_cannot_expose_private_data() -> None:
    value: JsonValue = [
        {
            "type": "company",
            "orgname": ["private"],
            "id": {"email": "private"},
            "name": ["private"],
            "reseller": 1,
            "corporate": False,
            "contact": {"name": "private"},
            "phone": "private",
        },
        [{"id": "public-id", "email": "private"}, "private"],
    ]
    assert OrganizationRedactor().filter(value, Disclosure()) == [
        {"type": "company", "corporate": False},
        [{"id": "public-id"}, None],
    ]
