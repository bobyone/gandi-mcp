# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Endpoint catalogue for configuration templates."""

from gandi_mcp.i18n.message import N_
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation_category import OperationCategory as Category

TEMPLATES = ("template", "templates")
ITEM = (*TEMPLATES, "{template_id}")
LIST = Endpoint(
    "template_list",
    "GET",
    TEMPLATES,
    Category.READ,
    query=frozenset({"page", "per_page"}),
    private_errors=True,
)
DETAILS = Endpoint("template_details", "GET", ITEM, Category.READ, private_errors=True)
DISPATCH = Endpoint(
    "template_dispatch_status",
    "GET",
    ("template", "dispatch", "{dispatch_id}"),
    Category.READ,
    private_errors=True,
)
CREATE = Endpoint(
    "template_create",
    "POST",
    TEMPLATES,
    Category.WRITE,
    query=frozenset({"sharing_id"}),
    private_errors=True,
)
UPDATE = Endpoint("template_update", "PATCH", ITEM, Category.WRITE, private_errors=True)
DELETE = Endpoint(
    "template_delete",
    "DELETE",
    ITEM,
    Category.DESTRUCTIVE,
    description=N_("Delete configuration template {template_id}."),
    private_errors=True,
)
APPLY = Endpoint(
    "template_apply",
    "POST",
    ITEM,
    Category.DESTRUCTIVE,
    description=N_(
        "Apply configuration template {template_id} to {domain}. "
        "This can replace live DNS settings."
    ),
    follow_up=DISPATCH.name,
    private_errors=True,
)
