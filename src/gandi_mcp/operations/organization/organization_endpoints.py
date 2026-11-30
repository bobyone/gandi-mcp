# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Catalogue of the endpoints exposed by the Organization tools."""

from gandi_mcp.i18n.message import N_
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation_category import OperationCategory

READ = OperationCategory.READ
DESTRUCTIVE = OperationCategory.DESTRUCTIVE
USER_INFO_PATH = ("organization", "user-info")
ORGANIZATIONS_PATH = ("organization", "organizations")
ORGANIZATION_PATH = (*ORGANIZATIONS_PATH, "{organization}")
CUSTOMERS_PATH = (*ORGANIZATION_PATH, "customers")
CUSTOMER_PATH = (*CUSTOMERS_PATH, "{customer}")

IDENTITY = Endpoint("user_identity", "GET", USER_INFO_PATH, READ, private_errors=True)
DETAILS = Endpoint("organization_details", "GET", ORGANIZATION_PATH, READ, private_errors=True)
CUSTOMERS = Endpoint(
    "organization_customers",
    "GET",
    CUSTOMERS_PATH,
    READ,
    frozenset({"name", "sort_by", "page", "per_page"}),
    private_errors=True,
)
CUSTOMER = Endpoint("organization_customer", "GET", CUSTOMER_PATH, READ, private_errors=True)
CREATE = Endpoint(
    "organization_create",
    "POST",
    ORGANIZATIONS_PATH,
    OperationCategory.WRITE,
    description=N_("create an organization ({settings})"),
    private_errors=True,
)
UPDATE = Endpoint(
    "organization_update",
    "PATCH",
    ORGANIZATION_PATH,
    OperationCategory.WRITE,
    description=N_("update organization {organization} ({settings})"),
    private_errors=True,
)
CUSTOMER_CREATE = Endpoint(
    "organization_customer_create",
    "POST",
    CUSTOMERS_PATH,
    OperationCategory.WRITE,
    description=N_("create a customer of reseller {organization} ({settings})"),
    private_errors=True,
)
CUSTOMER_UPDATE = Endpoint(
    "organization_customer_update",
    "PATCH",
    CUSTOMER_PATH,
    OperationCategory.WRITE,
    description=N_("update customer {customer} of reseller {organization} ({settings})"),
    private_errors=True,
)
DELETE = Endpoint(
    "organization_delete",
    "DELETE",
    ORGANIZATION_PATH,
    DESTRUCTIVE,
    description=N_("delete the organization {target}"),
    private_errors=True,
)
CUSTOMER_DELETE = Endpoint(
    "organization_customer_delete",
    "DELETE",
    CUSTOMER_PATH,
    DESTRUCTIVE,
    description=N_("delete the customer {target} from reseller {organization}"),
    private_errors=True,
)
CUSTOMER_RELEASE = Endpoint(
    "organization_customer_release",
    "POST",
    (*ORGANIZATION_PATH, "action"),
    DESTRUCTIVE,
    description=N_("release the customer {target} from reseller {organization}"),
    private_errors=True,
)
