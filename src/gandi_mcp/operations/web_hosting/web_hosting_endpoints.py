# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Endpoints from https://api.gandi.net/docs/simplehosting/."""

from gandi_mcp.i18n.message import N_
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
VIRTUAL_HOST_CREATE = Endpoint(
    "web_hosting_virtual_host_create",
    "POST",
    VIRTUAL_HOSTS,
    OperationCategory.WRITE,
    follow_up=VIRTUAL_HOST_DETAILS.name,
    private_errors=True,
)
VIRTUAL_HOST_DELETE = Endpoint(
    "web_hosting_virtual_host_delete",
    "DELETE",
    VIRTUAL_HOST,
    OperationCategory.DESTRUCTIVE,
    description=N_(
        "delete the virtual host {virtual_host} from Web Hosting instance {instance_id}"
    ),
    private_errors=True,
)
VIRTUAL_HOST_CACHE_PURGE = Endpoint(
    "web_hosting_virtual_host_cache_purge",
    "DELETE",
    (*VIRTUAL_HOST, "cache"),
    OperationCategory.DESTRUCTIVE,
    description=N_(
        "purge the cache of virtual host {virtual_host} on Web Hosting instance {instance_id}"
    ),
    private_errors=True,
)
VIRTUAL_HOST_HTTPS_STRATEGY_UPDATE = Endpoint(
    "web_hosting_virtual_host_https_strategy_update",
    "PATCH",
    VIRTUAL_HOST,
    OperationCategory.DESTRUCTIVE,
    description=N_(
        "set the HTTPS strategy of virtual host {virtual_host} on Web Hosting instance "
        "{instance_id} to {https_strategy}"
    ),
    private_errors=True,
)
