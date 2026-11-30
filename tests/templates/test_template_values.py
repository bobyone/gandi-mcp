# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate configuration template settings and dispatch state."""

import pytest

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.content.template_metadata_filter import TemplateMetadataFilter
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.templates.exceptions import InvalidTemplateInputError
from gandi_mcp.templates.template_dispatch import dispatch_view
from gandi_mcp.templates.template_payload import payload_from_text
from gandi_mcp.templates.template_reference import reference

ID = "0f7326c2-0264-11eb-b47b-00163e7504b8"


def test_validate_and_normalize_every_namespace() -> None:
    settings = payload_from_text(
        """{"dns:records":{"records":[{"name":"@", "type":"a",
             "values":["192.0.2.1"],"ttl":300}]},
             "domain:nameservers":{"service":"custom","addresses":["NS1.EXAMPLE.NET",
             "ns2.example.net"]},"domain:mailboxes":{"values":[{"login":"contact"}]},
             "domain:webredirs":{"values":[{"type":"http301","host":"www",
             "url":"https://example.net/","protocol":"https","override":true}]}}"""
    )
    assert settings == {
        "dns:records": {
            "records": [{"name": "@", "type": "A", "values": ["192.0.2.1"], "ttl": 300}]
        },
        "domain:nameservers": {
            "service": "custom",
            "addresses": ["ns1.example.net", "ns2.example.net"],
        },
        "domain:mailboxes": {"values": [{"login": "contact"}]},
        "domain:webredirs": {
            "values": [
                {
                    "type": "http301",
                    "host": "www",
                    "url": "https://example.net/",
                    "override": True,
                    "protocol": "https",
                }
            ]
        },
    }


@pytest.mark.parametrize(
    "settings",
    [
        '{"dns:records":{"default":true,"records":[{"name":"@","type":"A","values":["192.0.2.1"]}]}}',
        '{"dns:records":{"records":[{"name":"@","type":"A","values":["invalid"]}]}}',
        '{"domain:nameservers":{"service":"livedns","addresses":["ns1.example.net"]}}',
        '{"domain:nameservers":{"service":"custom","addresses":[]}}',
        '{"domain:webredirs":{"values":[{"type":"http301","url":"javascript:example"}]}}',
        '{"domain:mailboxes":{"values":[{"login":"private@example.net"}]}}',
        '{"domain:mailboxes":{"values":[{"login":"x"},{"login":"y"},{"login":"z"}]}}',
        '{"domain:mailboxes":{"values":[{"login":"x"},{"login":"X"}]}}',
        '{"domain:mailboxes":{},"domain:mailboxes":{}}',
        '{"new:unknown":{}}',
    ],
)
def test_invalid_settings_are_refused_without_private_values(settings: str) -> None:
    with pytest.raises(InvalidTemplateInputError) as error:
        payload_from_text(settings)
    assert "private@example.net" not in str(error.value)


@pytest.mark.parametrize(
    ("global_state", "task_states", "expected"),
    [
        (0, [], "pending"),
        (0, [0], "pending"),
        (10, [0], "running"),
        (0, [10], "running"),
        (0, [20, 0], "running"),
        (0, [20, 20], "done"),
        (0, [20, 30], "failed"),
        (30, [0], "failed"),
        (20, [], "done"),
    ],
)
def test_dispatch_state(global_state: int, task_states: list[int], expected: str) -> None:
    result = dispatch_view(
        {
            "id": ID,
            "state": global_state,
            "task_status": {str(i): {"status": s} for i, s in enumerate(task_states)},
        }
    )
    assert result == {"id": ID, "state": expected, "tasks": {}}


@pytest.mark.parametrize("value", [None, True, 31, "pending"])
def test_unknown_dispatch_state_is_refused(value: JsonValue) -> None:
    with pytest.raises(GandiUnexpectedResponseError):
        dispatch_view({"id": ID, "state": value})


def test_extract_reference_without_exposing_the_url() -> None:
    assert reference(f"https://api.gandi.net/v5/template/dispatch/{ID}", "dispatch") == ID
    with pytest.raises(GandiUnexpectedResponseError):
        reference(f"/v5/template/templates/{ID}", "dispatch")


def test_free_text_limit_preserves_template_references() -> None:
    filter_ = TemplateMetadataFilter(LongTextFilter(4))
    assert filter_.filter(
        [{"id": ID, "name": "Starter", "namespaces": ["domain:mailboxes"]}], Disclosure()
    ) == [
        {
            "id": ID,
            "name": {"withheld": "long_text", "length": 7},
            "namespaces": ["domain:mailboxes"],
        }
    ]
    assert filter_.filter({"dispatch_id": ID}, Disclosure()) == {"dispatch_id": ID}
