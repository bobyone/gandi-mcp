# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

import pytest

from gandi_mcp.organizations.organization_type import OrganizationType


def test_recognizes_gandi_organization_types() -> None:
    assert [kind.value for kind in OrganizationType] == [
        "individual",
        "company",
        "association",
        "publicbody",
    ]
    with pytest.raises(ValueError, match="not a valid OrganizationType"):
        OrganizationType("unknown")
