# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Interpret the state of a Gandi template dispatch."""

from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.templates.template_reference import upstream_identifier
from gandi_mcp.templates.template_view import NAMESPACES, template_object

STATES = {0: "pending", 10: "running", 20: "done", 30: "failed"}


def _state(value: JsonValue) -> str:
    if type(value) is not int or value not in STATES:
        raise GandiUnexpectedResponseError("Gandi returned an unknown template dispatch state")
    return STATES[value]


def dispatch_view(data: JsonValue) -> JsonValue:
    dispatch = template_object(data)
    overall = _state(dispatch.get("state"))
    raw_tasks = template_object(dispatch.get("task_status", {}))
    tasks = {
        namespace: _state(template_object(task).get("status"))
        for namespace, task in raw_tasks.items()
    }
    statuses = set(tasks.values())
    if overall in {"done", "failed"} or (statuses and statuses <= {"done", "failed"}):
        overall = "failed" if overall == "failed" or "failed" in statuses else "done"
    elif overall == "running" or statuses & {"done", "failed", "running"}:
        overall = "running"
    return {
        "id": upstream_identifier(dispatch.get("id")),
        "state": overall,
        "tasks": {key: state for key, state in tasks.items() if key in NAMESPACES},
    }
