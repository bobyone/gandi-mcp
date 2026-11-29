# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Protocol tests of the certificate changes and orders, over doubles of Gandi."""

import json
from dataclasses import dataclass
from typing import Any

import mcp_types as types
import pytest
from mcp.client import Client

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.certificates.quotes.certificate_quote_request import CertificateQuoteRequest
from gandi_mcp.certificates.quotes.gandi.gandi_certificate_quote_provider import (
    GandiCertificateQuoteProvider,
)
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.pending_confirmations import PendingConfirmations
from gandi_mcp.content.certificate_redactor import CertificateRedactor
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.content.secret_field_filter import SecretFieldFilter
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.operations.order_executor import OrderExecutor
from gandi_mcp.protocol.error_presenter import (
    DCV_RESEND,
    DRY_RUN_REJECTED,
    INVALID_INPUT,
    NOT_RENEWABLE,
    NOT_REPLACEABLE,
    NOT_REVOCABLE,
    QUOTE_UNAVAILABLE,
    READ_ONLY,
    TOO_MANY_NAMES,
    ErrorPresenter,
)
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.certificates.certificate_order_tools import CertificateOrderTools
from gandi_mcp.protocol.tools.certificates.certificate_write_tools import CertificateWriteTools
from gandi_mcp.protocol.tools.domains.domain_order_runner import DomainOrderRunner
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.quotes.composite.composite_quote_provider import CompositeQuoteProvider
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.token_entry.token_entry_service import TokenEntryService
from gandi_mcp.token_entry.token_entry_sessions import TokenEntrySessions
from tests.doubles.fake_browser import FakeBrowser
from tests.doubles.fake_confirmation_page import FakeConfirmationPage
from tests.doubles.fake_token_entry_page import FakeTokenEntryPage
from tests.doubles.in_memory_preferences_store import InMemoryPreferencesStore
from tests.doubles.in_memory_secret_store import InMemorySecretStore
from tests.doubles.in_memory_work_directory import InMemoryWorkDirectory
from tests.doubles.routed_gandi_client import RoutedGandiClient
from tests.doubles.source_translator import SourceTranslator
from tests.doubles.stub_token_verifier import StubTokenVerifier

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
ID = "8f1f4c5a-3e1b-4f6b-9e1d-1b2c3d4e5f60"
CERTIFICATE = ("certificate", "issued-certs", ID)
CSR = "-----BEGIN CERTIFICATE REQUEST-----\nMIIBYjCB\nzA==\n-----END CERTIFICATE REQUEST-----\n"
DETAILS: dict[str, JsonValue] = {
    "id": ID,
    "cn": "example.com",
    "status": "valid",
    "dcv_method": "dns",
    "renewable": True,
    "reissuable": True,
    "package": {"name": "cert_std_3_0_0"},
    "contact": {"given": "Ada", "family": "Lovelace"},
}
PACKAGE: dict[str, JsonValue] = {"name": "cert_std_3_0_0", "max_domains": 3, "wildcard": False}
PRICES: dict[str, JsonValue] = {
    "currency": "EUR",
    "products": [
        {
            "name": "cert_std_3_0_0",
            "process": "create",
            "prices": [
                {
                    "duration_unit": "y",
                    "min_duration": 1,
                    "max_duration": 1,
                    "price_before_taxes": 40,
                    "price_after_taxes": 48,
                }
            ],
        },
        {
            "name": "cert_std_3_0_0",
            "process": "renew",
            "prices": [
                {
                    "duration_unit": "m",
                    "min_duration": 12,
                    "max_duration": 12,
                    "price_before_taxes": "35.00",
                    "price_after_taxes": "42.00",
                }
            ],
        },
    ],
}


@dataclass
class Setup:
    server: Any
    accounts: AccountService
    gandi: RoutedGandiClient
    files: InMemoryWorkDirectory
    pending: PendingConfirmations
    page: FakeConfirmationPage


def build(*, orders_enabled: bool = True) -> tuple[Setup, Any]:
    secrets, verifier = InMemorySecretStore(), StubTokenVerifier()
    verifier.accept(Environment.SANDBOX, TOKEN)
    accounts = AccountService(InMemoryPreferencesStore(), secrets, verifier)
    translator, presenter = SourceTranslator(), LinkPresenter(FakeBrowser())
    pending, page = PendingConfirmations(300), FakeConfirmationPage()
    confirmation = ConfirmationService(
        [LocalLinkChannel(pending, page, presenter, translator)], pending
    )
    tools = AccountsTools(
        accounts,
        confirmation,
        TokenEntryService(TokenEntrySessions(600), FakeTokenEntryPage(), presenter, translator),
        ErrorPresenter(translator, LongTextFilter(280)),
        translator,
    )
    gandi, files = RoutedGandiClient(accept_writes=True), InMemoryWorkDirectory()
    gandi.answer(CERTIFICATE, DETAILS)
    gandi.answer(("certificate", "packages", "cert_std_3_0_0"), PACKAGE)
    gandi.answer(("billing", "price", "issued-cert"), PRICES)
    gandi.answer_to(
        "POST",
        ("certificate", "dcv_params"),
        {"fqdns": ["example.com", "www.example.com"], "dcv_method": "dns"},
        200,
    )
    filters = [CertificateRedactor(), SecretFieldFilter(), LongTextFilter(280)]
    executor = OperationExecutor(accounts, secrets, gandi, confirmation)
    orders = OrderExecutor(
        accounts,
        secrets,
        gandi,
        confirmation,
        quotes=CompositeQuoteProvider(
            {CertificateQuoteRequest: GandiCertificateQuoteProvider(gandi)}
        ),
        translator=translator,
    )
    modules = [
        CertificateWriteTools(EndpointToolRunner(executor, tools, filters), files),
        CertificateOrderTools(
            DomainOrderRunner(orders, tools, filters), files, orders_enabled=orders_enabled
        ),
    ]
    setup = Setup(create_server("1.0.0", modules), accounts, gandi, files, pending, page)
    return setup, translator


@pytest.fixture
async def setup() -> Setup:
    built, _ = build()
    await built.accounts.add(AccountDraft(AccountName("Perso"), Environment.SANDBOX), TOKEN)
    built.files.files["example.csr"] = CSR
    return built


def data(result: types.CallToolResult) -> dict[str, Any]:
    assert not result.is_error, result.content
    assert isinstance(result.structured_content, dict)
    return result.structured_content


def error_text(result: types.CallToolResult) -> str:
    assert result.is_error
    block = result.content[0]
    assert isinstance(block, types.TextContent)
    return block.text


async def call(setup: Setup, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
    async with Client(setup.server) as session:
        return await session.call_tool(name, arguments)


async def confirmed(setup: Setup, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    first = data(await call(setup, name, arguments))
    assert first["status"] == "confirmation_pending"
    setup.pending.answer(first["confirmation_id"], True)
    return data(await call(setup, name, {**arguments, "confirmation_id": first["confirmation_id"]}))


def writes(setup: Setup) -> list[tuple[str, tuple[str, ...], JsonValue, bool]]:
    return [sent for sent in setup.gandi.sent if sent[0] != "GET"]


def description(setup: Setup) -> tuple[str, dict[str, object]]:
    text = setup.page.opened[-1].request.description
    return text.message.singular, dict(text.params)


async def test_the_orders_are_listed_only_behind_their_flag() -> None:
    hidden, _ = build(orders_enabled=False)
    shown, _ = build()

    async with Client(hidden.server) as session:
        without = {tool.name for tool in (await session.list_tools()).tools}
    async with Client(shown.server) as session:
        listed = {tool.name: tool for tool in (await session.list_tools()).tools}

    assert "certificate_order" not in without
    assert "certificate_renew" not in without
    assert {"certificate_order", "certificate_renew"} <= set(listed)
    for name in ("certificate_revoke", "certificate_update"):
        hints = listed[name].annotations
        assert hints is not None
        assert hints.destructive_hint
    tags = listed["certificate_tags_add"].annotations
    assert tags is not None
    assert not tags.destructive_hint


async def test_tags_and_the_dcv_method_change_without_confirmation(setup: Setup) -> None:
    for name, arguments in (
        ("certificate_tags_add", {"tags": ["web ", "web", "prod"]}),
        ("certificate_tags_remove", {"tags": ["old"]}),
        ("certificate_tags_replace", {"tags": []}),
        ("certificate_dcv_method_set", {"dcv_method": "http", "organization_id": None}),
    ):
        result = data(await call(setup, name, {"certificate_id": ID, **arguments}))
        assert result["status"] == "done", name

    assert [(method, path[-1], body) for method, path, body, _ in writes(setup)] == [
        ("PATCH", "tags", {"add": ["web", "prod"], "remove": []}),
        ("PATCH", "tags", {"add": [], "remove": ["old"]}),
        ("PUT", "tags", {"tags": []}),
        ("PATCH", "dcv", {"method": "http"}),
    ]
    assert setup.page.opened == []


async def test_the_dcv_email_is_resent_for_the_email_method_only(setup: Setup) -> None:
    refused = await call(setup, "certificate_dcv_resend", {"certificate_id": ID})
    setup.gandi.answer(CERTIFICATE, {**DETAILS, "dcv_method": "email"})
    sent = data(await call(setup, "certificate_dcv_resend", {"certificate_id": ID}))

    assert DCV_RESEND.singular in error_text(refused)
    assert sent["status"] == "done"
    assert [(method, path[-1]) for method, path, _, _ in writes(setup)] == [("PUT", "dcv")]


async def test_an_update_is_checked_confirmed_with_the_name_then_sent(setup: Setup) -> None:
    arguments = {
        "certificate_id": ID,
        "csr_file": "example.csr",
        "names": ["WWW.example.com"],
        "dcv_method": "dns",
    }

    result = await confirmed(setup, "certificate_update", arguments)

    assert result["status"] == "done"
    message, params = description(setup)
    assert "update the certificate" in message
    assert params == {"name": "example.com"}
    updates = [sent for sent in writes(setup) if sent[0] == "PATCH"]
    assert [dry_run for *_, dry_run in updates] == [True, False]
    assert updates[-1][2] == {"csr": CSR, "altnames": ["www.example.com"], "dcv_method": "dns"}


async def test_an_update_needs_a_change_and_a_reissuable_certificate(setup: Setup) -> None:
    empty = await call(setup, "certificate_update", {"certificate_id": ID})
    setup.gandi.answer(CERTIFICATE, {**DETAILS, "reissuable": False})
    refused = await call(setup, "certificate_update", {"certificate_id": ID, "dcv_method": "dns"})

    assert INVALID_INPUT.singular in error_text(empty)
    assert NOT_REPLACEABLE.singular in error_text(refused)
    assert writes(setup) == []


async def test_a_refused_dry_run_stops_the_update(setup: Setup) -> None:
    setup.gandi.answer_to(
        "PATCH",
        CERTIFICATE,
        {"status": "error", "errors": [{"name": "csr", "description": "bad CSR"}]},
        200,
    )

    refused = await call(setup, "certificate_update", {"certificate_id": ID, "dcv_method": "dns"})

    assert DRY_RUN_REJECTED.singular in error_text(refused)
    assert setup.page.opened == []


async def test_only_a_valid_certificate_is_revoked_after_confirmation(setup: Setup) -> None:
    result = await confirmed(setup, "certificate_revoke", {"certificate_id": ID})
    setup.gandi.answer(CERTIFICATE, {**DETAILS, "status": "revoked"})
    again = await call(setup, "certificate_revoke", {"certificate_id": ID})

    assert result["status"] == "done"
    assert description(setup)[1] == {"name": "example.com"}
    assert [(method, path) for method, path, _, _ in writes(setup)] == [("DELETE", CERTIFICATE)]
    assert NOT_REVOCABLE.singular in error_text(again)


async def test_a_resumed_revocation_checks_the_certificate_again(setup: Setup) -> None:
    first = data(await call(setup, "certificate_revoke", {"certificate_id": ID}))
    setup.pending.answer(first["confirmation_id"], True)
    setup.gandi.answer(CERTIFICATE, {**DETAILS, "status": "expired"})

    refused = await call(
        setup,
        "certificate_revoke",
        {"certificate_id": ID, "confirmation_id": first["confirmation_id"]},
    )

    assert NOT_REVOCABLE.singular in error_text(refused)
    assert writes(setup) == []


async def test_an_order_lists_the_names_and_the_price_then_orders_one_year(setup: Setup) -> None:
    arguments = {
        "package": "cert_std_3_0_0",
        "csr_file": "example.csr",
        "names": ["www.example.com"],
        "dcv_method": "dns",
    }

    result = await confirmed(setup, "certificate_order", arguments)

    assert result["status"] == "ordered"
    assert result["next_step"] == "Follow the operation with certificate_details."
    message, params = description(setup)
    assert "order a {package} certificate" in message
    assert params["names"] == "example.com, www.example.com"
    assert "48" in str(params["price"])
    orders = [sent for sent in writes(setup) if sent[1] == ("certificate", "issued-certs")]
    assert [dry_run for *_, dry_run in orders] == [True, False]
    assert orders[-1][2] == {
        "package": "cert_std_3_0_0",
        "csr": CSR,
        "duration": 1,
        "altnames": ["www.example.com"],
        "dcv_method": "dns",
    }
    price_query = next(query for method, path, query in setup.gandi.calls if path[0] == "billing")
    assert price_query == {"name": ["cert_std_3_0_0"], "processes": ["create"]}


async def test_an_order_refuses_names_the_package_does_not_cover(setup: Setup) -> None:
    setup.gandi.answer_to(
        "POST",
        ("certificate", "dcv_params"),
        {"fqdns": ["a.example.com", "b.example.com", "c.example.com", "d.example.com"]},
        200,
    )
    too_many = await call(
        setup, "certificate_order", {"package": "cert_std_3_0_0", "csr_file": "example.csr"}
    )
    setup.gandi.answer_to("POST", ("certificate", "dcv_params"), {"fqdns": ["*.example.com"]}, 200)
    wildcard = await call(
        setup, "certificate_order", {"package": "cert_std_3_0_0", "csr_file": "example.csr"}
    )
    no_csr = await call(setup, "certificate_order", {"package": "cert_std_3_0_0"})

    assert TOO_MANY_NAMES.singular in error_text(too_many)
    assert TOO_MANY_NAMES.singular in error_text(wildcard)
    assert INVALID_INPUT.singular in error_text(no_csr)
    assert [sent for sent in writes(setup) if sent[1][-1] == "issued-certs"] == []


async def test_an_order_without_a_price_is_refused(setup: Setup) -> None:
    setup.gandi.answer(("billing", "price", "issued-cert"), {"currency": "EUR", "products": []})

    refused = await call(
        setup, "certificate_order", {"package": "cert_std_3_0_0", "csr_file": "example.csr"}
    )

    assert QUOTE_UNAVAILABLE.singular in error_text(refused)
    assert setup.page.opened == []


async def test_a_renewal_is_priced_as_its_package_for_twelve_months(setup: Setup) -> None:
    result = await confirmed(setup, "certificate_renew", {"certificate_id": ID})
    setup.gandi.answer(CERTIFICATE, {**DETAILS, "renewable": False})
    refused = await call(setup, "certificate_renew", {"certificate_id": ID})

    assert result["status"] == "ordered"
    message, params = description(setup)
    assert "renew the certificate" in message
    assert params["name"] == "example.com"
    assert "42" in str(params["price"])
    renewals = [sent for sent in writes(setup) if sent[1] == CERTIFICATE]
    assert [(body, dry_run) for _, _, body, dry_run in renewals] == [
        ({"duration": 1}, True),
        ({"duration": 1}, False),
    ]
    assert NOT_RENEWABLE.singular in error_text(refused)


async def test_a_read_only_account_changes_and_orders_nothing(setup: Setup) -> None:
    await setup.accounts.update(AccountName("Perso"), read_only=True)

    for name, arguments in (
        ("certificate_tags_add", {"certificate_id": ID, "tags": ["x"]}),
        ("certificate_dcv_resend", {"certificate_id": ID}),
        ("certificate_update", {"certificate_id": ID, "dcv_method": "dns"}),
        ("certificate_revoke", {"certificate_id": ID}),
        ("certificate_order", {"package": "cert_std_3_0_0", "csr_file": "example.csr"}),
        ("certificate_renew", {"certificate_id": ID}),
    ):
        assert READ_ONLY.singular in error_text(await call(setup, name, arguments)), name

    assert writes(setup) == []
    assert setup.page.opened == []


async def test_no_contact_reaches_the_model_after_a_change(setup: Setup) -> None:
    setup.gandi.answer_to("PATCH", (*CERTIFICATE, "tags"), DETAILS, 202)

    result = data(await call(setup, "certificate_tags_add", {"certificate_id": ID, "tags": ["x"]}))

    assert "Lovelace" not in json.dumps(result)
