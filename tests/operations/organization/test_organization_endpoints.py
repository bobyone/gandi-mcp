# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

import pytest

from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.organization import organization_endpoints as endpoints


@pytest.mark.parametrize(
    ("endpoint", "path", "query"),
    [
        (endpoints.IDENTITY, ("organization", "user-info"), set()),
        (endpoints.DETAILS, ("organization", "organizations", "{organization}"), set()),
        (
            endpoints.CUSTOMERS,
            ("organization", "organizations", "{organization}", "customers"),
            {"name", "sort_by", "page", "per_page"},
        ),
        (
            endpoints.CUSTOMER,
            ("organization", "organizations", "{organization}", "customers", "{customer}"),
            set(),
        ),
    ],
)
def test_organization_read_endpoints_keep_upstream_errors_private(
    endpoint: Endpoint,
    path: tuple[str, ...],
    query: set[str],
) -> None:
    assert (endpoint.method, endpoint.path, endpoint.query) == ("GET", path, frozenset(query))
    assert not endpoint.category.is_write
    assert not endpoint.confirmed
    assert endpoint.private_errors


@pytest.mark.parametrize(
    "endpoint", [endpoints.DELETE, endpoints.CUSTOMER_DELETE, endpoints.CUSTOMER_RELEASE]
)
def test_organization_removals_require_confirmation(endpoint: Endpoint) -> None:
    assert endpoint.category.is_write
    assert endpoint.confirmed
    assert endpoint.private_errors
