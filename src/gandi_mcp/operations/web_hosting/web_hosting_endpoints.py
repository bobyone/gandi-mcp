# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Read endpoints from https://api.gandi.net/docs/simplehosting/."""

from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation_category import OperationCategory

READ = OperationCategory.READ
PAGINATION = frozenset({"page", "per_page"})
INSTANCES = ("simplehosting", "instances")
INSTANCE = (*INSTANCES, "{instance_id}")
VIRTUAL_HOSTS = (*INSTANCE, "vhosts")
VIRTUAL_HOST = (*VIRTUAL_HOSTS, "{virtual_host}")

INSTANCE_LIST = Endpoint(
    "web_hosting_instance_list", "GET", INSTANCES, READ, PAGINATION, private_errors=True
)
INSTANCE_DETAILS = Endpoint(
    "web_hosting_instance_details", "GET", INSTANCE, READ, private_errors=True
)
VIRTUAL_HOST_LIST = Endpoint(
    "web_hosting_virtual_host_list", "GET", VIRTUAL_HOSTS, READ, PAGINATION, private_errors=True
)
VIRTUAL_HOST_DETAILS = Endpoint(
    "web_hosting_virtual_host_details", "GET", VIRTUAL_HOST, READ, private_errors=True
)
