# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Catalogue of the Gandi Billing API endpoints (https://api.gandi.net/docs/billing/)."""

from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation_category import OperationCategory

READ = OperationCategory.READ

SUMMARY = Endpoint("billing_summary", "GET", ("billing", "info"), READ)
ORGANIZATION_SUMMARY = Endpoint(
    "billing_organization_summary", "GET", ("billing", "info", "{organization}"), READ
)
PRICES = Endpoint(
    "billing_prices",
    "GET",
    ("billing", "price", "{type}"),
    READ,
    frozenset(
        {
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
    ),
)
