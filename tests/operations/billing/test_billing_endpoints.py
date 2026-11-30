# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

import pytest

from gandi_mcp.operations.billing import billing_endpoints as endpoints
from gandi_mcp.operations.endpoint.endpoint import Endpoint


@pytest.mark.parametrize(
    ("endpoint", "path"),
    [
        (endpoints.SUMMARY, ("billing", "info")),
        (endpoints.ORGANIZATION_SUMMARY, ("billing", "info", "{organization}")),
        (endpoints.PRICES, ("billing", "price", "{type}")),
    ],
)
def test_billing_endpoints_use_read_only_gandi_routes(
    endpoint: Endpoint,
    path: tuple[str, ...],
) -> None:
    assert (endpoint.method, endpoint.path) == ("GET", path)
    assert not endpoint.category.is_write
    assert not endpoint.confirmed


def test_the_price_endpoint_declares_the_supported_query_parameters() -> None:
    assert endpoints.PRICES.query == {
        "name",
        "processes",
        "currency",
        "duration_unit",
        "max_duration",
        "country",
        "extension",
        "grid",
        "page",
        "per_page",
        "sharing_id",
    }
