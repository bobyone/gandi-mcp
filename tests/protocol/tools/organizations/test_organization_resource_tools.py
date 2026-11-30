# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise Organization through the MCP protocol."""

import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.content.organization_redactor import OrganizationRedactor
from gandi_mcp.gandi.exceptions import GandiConflictError
from gandi_mcp.gandi.gandi_response import GandiResponse
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.error_presenter import DELETION_CONFLICT
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.organizations.organization_resource_tools import (
    OrganizationResourceTools,
)
from tests.doubles.fake_confirmation_page import FakeConfirmationPage
from tests.doubles.fake_gandi_client import FakeGandiClient
from tests.doubles.source_translator import SourceTranslator
from tests.protocol.tools import test_accounts_tools as accounts_tests
from tests.protocol.tools.test_accounts_tools import TOKEN, Setup, data, error_text

pytestmark = pytest.mark.anyio
setup = accounts_tests.setup
ORGANIZATION = "c808963d-0990-4c9d-b2e7-a51dec9a04f6"
CUSTOMER = "f08c963d-0990-4c9d-b2e7-a51dec9a04f6"


def resource_client(setup: Setup, gandi: FakeGandiClient) -> Client:
    channel = LocalLinkChannel(
        setup.pending, FakeConfirmationPage(), LinkPresenter(setup.browser), SourceTranslator()
    )
    confirmation = ConfirmationService([channel], setup.pending)
    executor = OperationExecutor(setup.accounts, setup.secrets, gandi, confirmation)
    return Client(
        create_server(
            "1.0.0",
            [
                OrganizationResourceTools(
                    EndpointToolRunner(executor, setup.tools, (OrganizationRedactor(),))
                ),
            ],
        )
    )


async def test_account_can_read_minimized_identity_and_organizations(setup: Setup) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)
    gandi = FakeGandiClient(
        [
            GandiResponse(
                200,
                {
                    "id": ORGANIZATION,
                    "username": "alice",
                    "name": "Alice Doe",
                    "lang": "en",
                    "email": "alice@example.org",
                },
            ),
            GandiResponse(
                200,
                [
                    {
                        "name": "Alice",
                        "phone": "private",
                        "type": "individual",
                        "orgname": "private",
                        "id": CUSTOMER,
                    }
                ],
            ),
            GandiConflictError("Gandi refused", details=("private organization address",)),
        ]
    )
    async with resource_client(setup, gandi) as session:
        identity = data(await session.call_tool("user_identity", {}))
        assert identity["untrusted_data"] == {"id": ORGANIZATION, "username": "alice", "lang": "en"}
        customers = data(
            await session.call_tool("organization_customers", {"organization_id": ORGANIZATION})
        )
        assert customers["untrusted_data"] == [
            {"id": CUSTOMER, "name": "Alice", "type": "individual"}
        ]
        conflict = await session.call_tool(
            "organization_details", {"organization_id": ORGANIZATION}
        )
        assert "private" not in error_text(conflict)
    assert len(gandi.calls) == 3


async def test_customer_release_requires_confirmation_of_the_target(setup: Setup) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient(
        [
            GandiResponse(
                200, {"id": CUSTOMER, "name": "Customer", "email": "private@example.org"}
            ),
            GandiResponse(202, {"message": "Released private@example.org"}),
        ]
    )
    args = {"organization_id": ORGANIZATION, "customer_id": CUSTOMER}
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool("organization_customer_release", args))
        assert first["status"] == "confirmation_pending"
        assert len(gandi.calls) == 1
        assert gandi.calls[0].method == "GET"
        setup.pending.answer(first["confirmation_id"], True)
        finished = data(
            await session.call_tool(
                "organization_customer_release",
                {**args, "confirmation_id": first["confirmation_id"]},
            )
        )
        assert finished["status"] == "done"
        assert "private@example.org" not in str(finished)
    assert len(gandi.calls) == 2
    assert gandi.calls[1].method == "POST"
    assert gandi.calls[1].path == ("organization", "organizations", ORGANIZATION, "action")
    assert gandi.calls[1].body == {"action": "release_resellee", "params": {"id": CUSTOMER}}


REMOVALS = [
    ("organization_delete", {"organization_id": ORGANIZATION}),
    ("organization_customer_delete", {"organization_id": ORGANIZATION, "customer_id": CUSTOMER}),
    ("organization_customer_release", {"organization_id": ORGANIZATION, "customer_id": CUSTOMER}),
]


@pytest.mark.parametrize(("tool", "arguments"), REMOVALS)
async def test_read_only_account_cannot_remove_organizations_or_customers(
    setup: Setup, tool: str, arguments: dict[str, str]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)
    gandi = FakeGandiClient()
    async with resource_client(setup, gandi) as session:
        assert "read-only" in error_text(await session.call_tool(tool, arguments))

    assert not gandi.calls
    assert not setup.browser.opened


@pytest.mark.parametrize(("tool", "arguments"), REMOVALS[:2])
async def test_deletion_waits_for_confirmation_and_explains_a_gandi_conflict(
    setup: Setup, tool: str, arguments: dict[str, str]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient(
        [
            GandiResponse(200, {"name": "Private reference"}),
            GandiConflictError("Gandi refused", details=("Private billing address",)),
        ]
    )
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool(tool, arguments))
        resume = {**arguments, "confirmation_id": first["confirmation_id"]}
        waiting = data(await session.call_tool(tool, resume))
        assert first["status"] == waiting["status"] == "confirmation_pending"
        assert "Private reference" not in str(first)
        assert "Private reference" not in str(waiting)
        assert [call.method for call in gandi.calls] == ["GET"]
        assert len(setup.browser.opened) == 1

        setup.pending.answer(first["confirmation_id"], True)
        conflict = error_text(await session.call_tool(tool, resume))

    assert conflict.endswith(DELETION_CONFLICT.singular)
    assert "Private billing address" not in conflict
    read, deletion = gandi.calls
    assert deletion.method == "DELETE"
    assert deletion.path == read.path


@pytest.mark.parametrize(("tool", "arguments"), REMOVALS)
async def test_removal_confirmation_cannot_be_reused_for_another_target(
    setup: Setup, tool: str, arguments: dict[str, str]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient([GandiResponse(200, {"name": "First target"})])
    other = "886178f3-fc7d-42a5-9515-446f46304044"
    target = "customer_id" if "customer_id" in arguments else "organization_id"
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool(tool, arguments))
        confirmation_id = first["confirmation_id"]
        setup.pending.answer(confirmation_id, True)
        result = await session.call_tool(
            tool,
            {
                **arguments,
                target: other,
                "confirmation_id": confirmation_id,
            },
        )

    assert "for another operation" in error_text(result)
    assert [call.method for call in gandi.calls] == ["GET"]


CREATE_DETAILS = {
    "firstname": "Fictional",
    "lastname": "Contact",
    "email": "contact@example.org",
    "phone": "+33.123456789",
    "streetaddr": "1 Test Street",
    "city": "Paris",
}
WRITES = [
    ("organization_create", {"organization_type": "company", "country": "FR", "language": "fr"}),
    (
        "organization_customer_create",
        {
            "organization_id": ORGANIZATION,
            "organization_type": "individual",
            "country": "FR",
        },
    ),
    ("organization_update", {"organization_id": ORGANIZATION, "fields": ["email"]}),
    (
        "organization_customer_update",
        {
            "organization_id": ORGANIZATION,
            "customer_id": CUSTOMER,
            "fields": ["email"],
        },
    ),
]


@pytest.mark.parametrize(("tool", "arguments"), WRITES)
async def test_read_only_account_cannot_edit_organizations_or_customers(
    setup: Setup, tool: str, arguments: dict[str, str | list[str]]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX, True), TOKEN)
    gandi = FakeGandiClient()
    async with resource_client(setup, gandi) as session:
        assert "read-only" in error_text(await session.call_tool(tool, arguments))

    assert not gandi.calls
    assert not setup.browser.opened


@pytest.mark.parametrize(("tool", "arguments"), WRITES[:2])
async def test_creation_requires_private_inputs_and_returns_only_the_id(
    setup: Setup, tool: str, arguments: dict[str, str]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient(
        [
            GandiResponse(
                201,
                {
                    "id": CUSTOMER,
                    "message": "Created at 1 Test Street",
                    "other": "Unexpected private text",
                },
            )
        ]
    )
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool(tool, arguments))
        confirmation_id = first["confirmation_id"]
        assert first["status"] == "confirmation_pending"
        assert not gandi.calls
        request = setup.pending.get(confirmation_id).request
        private = dict(CREATE_DETAILS)
        expected_path: tuple[str, ...] = ("organization", "organizations")
        settings: dict[str, str | bool] = {"type": arguments["organization_type"], "country": "FR"}
        if tool == "organization_create":
            private.update(name="Test Organization", orgname="Test Legal Name")
            settings.update(lang="fr", reseller=False)
        else:
            expected_path += (ORGANIZATION, "customers")
        assert {item.key for item in request.private_inputs if item.required} == set(private)
        invalid = {"email": PrivateValue("bad-address", 254)}
        assert request.problems(None, invalid)
        setup.pending.answer(
            confirmation_id,
            True,
            private_values={key: PrivateValue(value, 254) for key, value in private.items()},
        )
        completed = data(
            await session.call_tool(
                tool,
                {
                    **arguments,
                    "confirmation_id": confirmation_id,
                },
            )
        )
        assert completed["untrusted_data"] == {"id": CUSTOMER}
    assert [(call.method, call.path, call.body) for call in gandi.calls] == [
        ("POST", expected_path, {**settings, **private})
    ]


@pytest.mark.parametrize(("tool", "arguments"), WRITES[2:])
async def test_updates_prefill_only_selected_fields_and_bind_the_confirmation(
    setup: Setup, tool: str, arguments: dict[str, str | list[str]]
) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    old_email = "old@example.org"
    new_email = "new@example.org"
    gandi = FakeGandiClient(
        [
            GandiResponse(200, {"email": old_email, "streetaddr": "Other private detail"}),
            GandiResponse(202, {"message": f"{old_email} changed to {new_email}"}),
        ]
    )
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool(tool, arguments))
        confirmation_id = first["confirmation_id"]
        assert old_email not in str(first)
        request = setup.pending.get(confirmation_id).request
        (email,) = request.private_inputs
        assert email.key == "email"
        assert email.initial == PrivateValue(old_email, 254)
        assert old_email not in repr(request)
        assert [call.method for call in gandi.calls] == ["GET"]
        setup.pending.answer(
            confirmation_id,
            True,
            private_values={"email": PrivateValue(new_email, 254)},
        )
        mismatched = await session.call_tool(
            tool,
            {**arguments, "fields": ["phone"], "confirmation_id": confirmation_id},
        )
        assert "for another operation" in error_text(mismatched)
        completed = data(
            await session.call_tool(
                tool,
                {**arguments, "confirmation_id": confirmation_id},
            )
        )
        assert completed["status"] == "done"
        assert old_email not in str(completed)
        assert new_email not in str(completed)
    read, change = gandi.calls
    assert change.method == "PATCH"
    assert change.path == read.path
    assert change.body == {"email": new_email}


async def test_organization_settings_alone_require_confirmation(setup: Setup) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient([GandiResponse(202, {})])
    arguments = {"organization_id": ORGANIZATION, "reseller": True}
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool("organization_update", arguments))
        assert not gandi.calls
        confirmation_id = first["confirmation_id"]
        request = setup.pending.get(confirmation_id).request
        assert request.private_description
        assert request.description.params["settings"] == "reseller=true"
        setup.pending.answer(confirmation_id, True)
        completed = data(
            await session.call_tool(
                "organization_update",
                {**arguments, "confirmation_id": confirmation_id},
            )
        )
        assert completed["status"] == "done"
    assert gandi.calls[0].body == {"reseller": True}


async def test_customer_email_propagation_requires_the_confirmed_email(setup: Setup) -> None:
    await setup.accounts.add(AccountDraft(AccountName("Tests"), Environment.SANDBOX), TOKEN)
    gandi = FakeGandiClient([GandiResponse(200, {}), GandiResponse(202, {})])
    tool = "organization_customer_update"
    arguments = {
        "organization_id": ORGANIZATION,
        "customer_id": CUSTOMER,
        "fields": ["email"],
        "email_propagation": "match",
    }
    async with resource_client(setup, gandi) as session:
        first = data(await session.call_tool(tool, arguments))
        confirmation_id = first["confirmation_id"]
        request = setup.pending.get(confirmation_id).request
        assert request.problems(None, {})
        assert request.description.params["settings"] == "sync_contact_email=match"
        setup.pending.answer(
            confirmation_id,
            True,
            private_values={"email": PrivateValue("new@example.org", 254)},
        )
        result = data(
            await session.call_tool(
                tool,
                {
                    **arguments,
                    "confirmation_id": confirmation_id,
                },
            )
        )
        assert result["status"] == "done"
    assert gandi.calls[-1].body == {"email": "new@example.org", "sync_contact_email": "match"}
