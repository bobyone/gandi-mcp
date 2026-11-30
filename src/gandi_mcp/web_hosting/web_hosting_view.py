# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Project Web Hosting results onto operational metadata for the model."""

from collections.abc import Callable
from http import HTTPStatus
from uuid import UUID

from gandi_mcp.domains.domain_name import DomainName
from gandi_mcp.domains.exceptions import InvalidDomainNameError
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.untrusted_result import UntrustedResult

INSTANCE_TEXT = frozenset({"name", "size", "status", "created_at", "expire_at"})
INSTANCE_FLAGS = frozenset({"available_upgrade", "snapshot_enabled", "subscription_cancelled"})
VIRTUAL_HOST_TEXT = frozenset({"status", "https_strategy", "created_at", "tls_validated_at"})


def _object(data: JsonValue) -> dict[str, JsonValue]:
    if not isinstance(data, dict):
        raise GandiUnexpectedResponseError("expected a Web Hosting resource")
    return data


def _metadata(
    data: dict[str, JsonValue], texts: frozenset[str], flags: frozenset[str]
) -> dict[str, JsonValue]:
    return {
        key: value
        for key, value in data.items()
        if (key in texts and isinstance(value, str)) or (key in flags and isinstance(value, bool))
    }


def instance_view(data: JsonValue) -> JsonValue:
    """Keep the instance identifier and top-level operational fields."""
    resource = _object(data)
    identifier = resource.get("id")
    if not isinstance(identifier, str):
        raise GandiUnexpectedResponseError("missing Web Hosting instance identifier")
    try:
        instance_id = str(UUID(identifier))
    except ValueError:
        raise GandiUnexpectedResponseError("invalid Web Hosting instance identifier") from None
    return {"id": instance_id, **_metadata(resource, INSTANCE_TEXT, INSTANCE_FLAGS)}


def virtual_host_view(data: JsonValue) -> JsonValue:
    """Keep the virtual host's domain name, status and HTTPS metadata."""
    resource = _object(data)
    domain = resource.get("fqdn")
    if not isinstance(domain, str):
        raise GandiUnexpectedResponseError("missing virtual host domain name")
    try:
        fqdn = DomainName(domain).value
    except InvalidDomainNameError:
        raise GandiUnexpectedResponseError("invalid virtual host domain name") from None
    return {
        "fqdn": fqdn,
        **_metadata(resource, VIRTUAL_HOST_TEXT, frozenset({"is_a_test_vhost"})),
    }


def collection_view(data: JsonValue, view: Callable[[JsonValue], JsonValue]) -> JsonValue:
    """Apply a resource view to each item in a page."""
    if not isinstance(data, list):
        raise GandiUnexpectedResponseError("expected a Web Hosting resource list")
    return [view(item) for item in data]


def created_virtual_host_view(result: UntrustedResult) -> JsonValue:
    """Project the virtual host returned with the acceptance of its creation."""
    if result.status != HTTPStatus.ACCEPTED:
        raise GandiUnexpectedResponseError("expected Web Hosting virtual host creation acceptance")
    return virtual_host_view(result.data)


def deleted_virtual_host_view(result: UntrustedResult) -> JsonValue:
    """Check that Gandi confirmed deletion and discard its response data."""
    return _empty_view(result, "expected Web Hosting virtual host deletion confirmation")


def purged_virtual_host_cache_view(result: UntrustedResult) -> JsonValue:
    """Check that Gandi confirmed the cache purge and discard its response data."""
    return _empty_view(result, "expected Web Hosting virtual host cache purge confirmation")


def updated_virtual_host_view(result: UntrustedResult) -> JsonValue:
    """Project the virtual host returned after its HTTPS strategy changed."""
    if result.status != HTTPStatus.OK:
        raise GandiUnexpectedResponseError("expected Web Hosting virtual host update confirmation")
    return virtual_host_view(result.data)


def _empty_view(result: UntrustedResult, unexpected_response: str) -> JsonValue:
    if result.status != HTTPStatus.NO_CONTENT:
        raise GandiUnexpectedResponseError(unexpected_response)
    return {}
