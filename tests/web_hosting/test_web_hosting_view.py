# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the model-visible Web Hosting metadata."""

from collections.abc import Callable

import pytest

from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.untrusted_result import UntrustedResult
from gandi_mcp.web_hosting.web_hosting_view import (
    collection_view,
    instance_view,
    updated_virtual_host_view,
    virtual_host_view,
)

INSTANCE_ID = "c808963d-0990-4c9d-b2e7-a51dec9a04f6"


def test_views_only_expose_expected_scalar_metadata() -> None:
    assert instance_view(
        {
            "id": INSTANCE_ID.upper(),
            "name": "Website",
            "status": {"text": "private configuration"},
            "size": "starter",
            "snapshot_enabled": False,
            "subscription_cancelled": 1,
            "access_information": {"admin_url": "https://private.example/"},
        }
    ) == {
        "id": INSTANCE_ID,
        "name": "Website",
        "size": "starter",
        "snapshot_enabled": False,
    }
    assert virtual_host_view(
        {
            "fqdn": "bücher.example",
            "status": "running",
            "is_a_test_vhost": True,
            "https_strategy": "redirect_HTTP_to_HTTPS",
            "deployment": {"git": {"url": "https://private.example/"}},
        }
    ) == {
        "fqdn": "xn--bcher-kva.example",
        "status": "running",
        "is_a_test_vhost": True,
        "https_strategy": "redirect_HTTP_to_HTTPS",
    }


@pytest.mark.parametrize(
    ("view", "body"),
    [
        (instance_view, []),
        (instance_view, {"password": "private"}),
        (instance_view, {"id": "unexpected"}),
        (virtual_host_view, {"fqdn": None}),
        (virtual_host_view, {"fqdn": "bad/name"}),
    ],
)
def test_malformed_resource_has_no_raw_fallback(
    view: Callable[[JsonValue], JsonValue], body: JsonValue
) -> None:
    with pytest.raises(GandiUnexpectedResponseError):
        view(body)


def test_collections_require_an_array_and_allow_empty_pages() -> None:
    assert collection_view([], instance_view) == []
    with pytest.raises(GandiUnexpectedResponseError):
        collection_view({"password": "private"}, instance_view)


def test_updated_virtual_host_requires_http_ok_and_projects_the_result() -> None:
    resource: JsonValue = {
        "fqdn": "example.com",
        "https_strategy": "HTTP_only",
        "application": "private",
    }
    assert updated_virtual_host_view(UntrustedResult(resource, status=200)) == {
        "fqdn": "example.com",
        "https_strategy": "HTTP_only",
    }
    with pytest.raises(GandiUnexpectedResponseError):
        updated_virtual_host_view(UntrustedResult(resource, status=202))
