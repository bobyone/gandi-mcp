# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Protocol tests of the mail read tools and their app-only versions (ADR 19, ADR 20).

The whole stack runs over doubles of the Gandi client, the keyring and the
preferences: gateways, offer detection, mail references, views and filters.
"""

import json
import logging
from dataclasses import dataclass
from typing import Any

import mcp_types as types
import pytest
from mcp.client import Client
from mcp.server.apps import Apps

from gandi_mcp.accounts.account_draft import AccountDraft
from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.pending_confirmations import PendingConfirmations
from gandi_mcp.content.address_redactor import AddressRedactor, hide_addresses
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.content.secret_field_filter import SecretFieldFilter
from gandi_mcp.gandi.exceptions import GandiValidationError
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.mail.gandi.current.current_mail_gateway import CurrentMailGateway
from gandi_mcp.mail.gandi.gandi_mail_offer_resolver import GandiMailOfferResolver
from gandi_mcp.mail.gandi.legacy.legacy_mail_gateway import LegacyMailGateway
from gandi_mcp.mail.hmac.hmac_mail_reference_codec import HmacMailReferenceCodec
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.views.mail_app_view import MailAppView
from gandi_mcp.mail.views.mail_model_view import MailModelView
from gandi_mcp.operations.mail.mail_read_factory import MailReadFactory
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write_factory import MailWriteFactory
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.protocol.app.app_resource import register_app_resource
from gandi_mcp.protocol.app.mail_app_tools import MailAppTools
from gandi_mcp.protocol.app_module import AppModule
from gandi_mcp.protocol.error_presenter import (
    APP_ONLY,
    INVALID_INPUT,
    MAIL_REFERENCE,
    NO_MAIL,
    OFFER_OPERATION,
    ErrorPresenter,
)
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.mail.mail_read_tools import MailReadTools
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.token_entry.token_entry_service import TokenEntryService
from gandi_mcp.token_entry.token_entry_sessions import TokenEntrySessions
from tests.doubles import mail_samples
from tests.doubles.fake_browser import FakeBrowser
from tests.doubles.fake_confirmation_page import FakeConfirmationPage
from tests.doubles.fake_token_entry_page import FakeTokenEntryPage
from tests.doubles.in_memory_preferences_store import InMemoryPreferencesStore
from tests.doubles.in_memory_secret_store import InMemorySecretStore
from tests.doubles.routed_gandi_client import RoutedGandiClient
from tests.doubles.source_translator import SourceTranslator
from tests.doubles.stub_token_verifier import StubTokenVerifier
from tests.protocol.app.test_accounts_app_tools import McpAppsSupport

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
CURRENT, LEGACY = mail_samples.CURRENT_DOMAIN, mail_samples.LEGACY_DOMAIN
MODEL_TOOLS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("mail_domains", {}),
    ("mail_domain", {"domain": CURRENT}),
    ("mail_domain", {"domain": LEGACY}),
    ("mail_mailboxes", {"domain": CURRENT}),
    ("mail_mailboxes", {"domain": LEGACY}),
    ("mail_forwards", {"domain": CURRENT}),
    ("mail_forwards", {"domain": LEGACY}),
    ("mail_slots", {"domain": CURRENT}),
    ("mail_slots", {"domain": LEGACY}),
    ("mail_products", {}),
    ("mail_slot_quota", {}),
)


@dataclass
class Setup:
    server: Any
    accounts: AccountService
    gandi: RoutedGandiClient
    secrets: InMemorySecretStore


class AppResource(AppModule):
    def register(self, apps: Apps) -> None:
        register_app_resource(apps, "<!doctype html><title>Gandi</title>")


@pytest.fixture
async def setup() -> Setup:
    secrets, verifier = InMemorySecretStore(), StubTokenVerifier()
    verifier.accept(Environment.SANDBOX, TOKEN)
    accounts = AccountService(InMemoryPreferencesStore(), secrets, verifier)
    await accounts.add(AccountDraft(AccountName("Perso"), Environment.SANDBOX), TOKEN)
    translator, presenter = SourceTranslator(), LinkPresenter(FakeBrowser())
    pending = PendingConfirmations(300)
    confirmation = ConfirmationService(
        [LocalLinkChannel(pending, FakeConfirmationPage(), presenter, translator)], pending
    )
    tools = AccountsTools(
        accounts,
        confirmation,
        TokenEntryService(TokenEntrySessions(600), FakeTokenEntryPage(), presenter, translator),
        ErrorPresenter(translator, LongTextFilter(280)),
        translator,
    )
    gandi = RoutedGandiClient()
    mail_samples.current(gandi)
    mail_samples.legacy(gandi)
    executor = OperationExecutor(accounts, secrets, gandi, confirmation)
    selector = MailGatewaySelector(
        GandiMailOfferResolver(), [LegacyMailGateway(), CurrentMailGateway()]
    )
    codec = HmacMailReferenceCodec(secrets)
    services = MailServices(selector, codec, MailReferenceResolver(selector, codec))
    model_runner = EndpointToolRunner(
        executor, tools, [AddressRedactor(), SecretFieldFilter(), LongTextFilter(280)]
    )
    app_runner = EndpointToolRunner(executor, tools, [SecretFieldFilter()])
    modules = [MailReadTools(model_runner, MailReadFactory(accounts, services, MailModelView()))]
    app_modules = [
        AppResource(),
        MailAppTools(
            app_runner,
            tools,
            MailReadFactory(accounts, services, MailAppView()),
            MailWriteFactory(accounts, services),
        ),
    ]
    server = create_server("1.0.0", modules, app_modules=app_modules)
    return Setup(server, accounts, gandi, secrets)


def data(result: types.CallToolResult) -> Any:
    assert not result.is_error, result.content
    assert isinstance(result.structured_content, dict)
    return result.structured_content["untrusted_data"]


def error_text(result: types.CallToolResult) -> str:
    assert result.is_error
    block = result.content[0]
    assert isinstance(block, types.TextContent)
    return block.text


async def call(
    setup: Setup, name: str, arguments: dict[str, Any], *, app: bool = False
) -> types.CallToolResult:
    extensions = [McpAppsSupport()] if app else []
    async with Client(setup.server, extensions=extensions) as session:
        return await session.call_tool(name, arguments)


async def reference(setup: Setup, domain: str, tool: str = "mail_mailboxes") -> str:
    return str(data(await call(setup, tool, {"domain": domain}))[0]["reference"])


async def test_no_address_nor_message_reaches_the_model(
    setup: Setup, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    shown = [
        json.dumps(data(await call(setup, name, arguments))) for name, arguments in MODEL_TOOLS
    ]
    for domain in (CURRENT, LEGACY):
        shown.append(
            json.dumps(
                data(
                    await call(
                        setup,
                        "mail_mailbox",
                        {"domain": domain, "mailbox": await reference(setup, domain)},
                    )
                )
            )
        )

    everything = "\n".join(shown) + caplog.text
    for personal in mail_samples.PERSONAL:
        assert personal not in everything
    joined = "\n".join(shown)
    assert hide_addresses(joined) == joined


async def test_the_model_sees_references_and_counts(setup: Setup) -> None:
    mailboxes = await call(setup, "mail_mailboxes", {"domain": CURRENT, "per_page": 10})
    forwards = data(await call(setup, "mail_forwards", {"domain": CURRENT}))
    legacy = data(await call(setup, "mail_mailboxes", {"domain": LEGACY}))

    listed = data(mailboxes)
    assert [item["reference"][:4] for item in listed] == ["mbx-"]
    assert listed[0] == {
        "reference": listed[0]["reference"],
        "domain": CURRENT,
        "offer": "current",
        "mailbox_type": "standard",
        "quota": 10485760,
        "quota_used": 2048,
        "expires_at": "2027-11-26T08:04:29Z",
        "antispam": True,
    }
    assert mailboxes.structured_content is not None
    assert mailboxes.structured_content["total_count"] == 3
    assert forwards == [
        {"reference": forwards[0]["reference"], "domain": CURRENT, "destination_count": 2}
    ]
    assert legacy[0]["issues"] == ["to_convert"]
    assert legacy[0]["offer"] == "legacy"
    assert legacy[0]["autorenew"] is True


async def test_a_mailbox_is_read_by_its_reference(setup: Setup) -> None:
    current = data(
        await call(
            setup, "mail_mailbox", {"domain": CURRENT, "mailbox": await reference(setup, CURRENT)}
        )
    )
    legacy = data(
        await call(
            setup, "mail_mailbox", {"domain": LEGACY, "mailbox": await reference(setup, LEGACY)}
        )
    )

    assert current["alias_count"] == 1
    assert current["autorenew"] is True
    assert current["responder"] == {
        "active": True,
        "starts_at": "2026-12-01T00:00:00Z",
        "ends_at": "2026-12-08T00:00:00Z",
    }
    assert legacy["alias_count"] == 1
    assert legacy["responder"] == {"active": True, "ends_at": "2026-12-08T00:00:00Z"}


async def test_references_are_stable_and_specific_to_the_account(setup: Setup) -> None:
    first = await reference(setup, CURRENT)
    again = await reference(setup, CURRENT)
    await setup.accounts.add(AccountDraft(AccountName("Pro"), Environment.SANDBOX), TOKEN)

    other = data(await call(setup, "mail_mailboxes", {"domain": CURRENT, "account": "Pro"}))
    refused = await call(
        setup, "mail_mailbox", {"domain": CURRENT, "mailbox": first, "account": "Pro"}
    )

    assert first == again
    assert other[0]["reference"] != first
    assert error_text(refused).endswith(MAIL_REFERENCE.singular)
    assert len(setup.secrets.secrets) == 1


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        ({"domain": CURRENT, "mailbox": "mbx-aaaaaaaaaaaaaaaaaaaaaaaaaa"}, MAIL_REFERENCE.singular),
        ({"domain": CURRENT, "mailbox": "ada@example.com"}, INVALID_INPUT.singular),
        ({"domain": CURRENT, "mailbox": "fwd-aaaaaaaaaaaaaaaaaaaaaaaaaa"}, INVALID_INPUT.singular),
        (
            {"domain": "unknown.example", "mailbox": "mbx-aaaaaaaaaaaaaaaaaaaaaaaaaa"},
            NO_MAIL.singular,
        ),
    ],
)
async def test_bad_references_and_domains_are_explained(
    setup: Setup, arguments: dict[str, str], expected: str
) -> None:
    result = await call(setup, "mail_mailbox", arguments)

    assert error_text(result).endswith(expected)
    assert "ada@example.com" not in error_text(result)


async def test_offer_specific_reads_explain_the_other_offer(setup: Setup) -> None:
    domain = data(await call(setup, "mail_domain", {"domain": LEGACY}))
    current = data(await call(setup, "mail_domain", {"domain": CURRENT}))

    assert domain == {
        "domain": LEGACY,
        "offer": "legacy",
        "mail_settings": {"antispam": "mixed", "dkim": "active", "offer_version": 2},
    }
    assert current["dns_validation"]["spf"] is False
    assert current["dns_validation"]["expected_records"] == {
        "MX": ["@ 10800 IN MX 10 spool.mail.gandi.net."]
    }
    assert OFFER_OPERATION.singular  # shown when a legacy gateway lacks a capability


async def test_a_domain_moved_to_the_other_offer_is_detected_again(setup: Setup) -> None:
    assert data(await call(setup, "mail_mailboxes", {"domain": LEGACY}))[0]["offer"] == "legacy"
    setup.gandi.routes[("GET", ("email", "mailboxes", LEGACY))] = GandiValidationError(
        "refused", ("You can't manage the mailboxes v4 of example.net with this API.",)
    )
    setup.gandi.answer(("email", "offers", LEGACY), {"status": "active", "version": 4})
    setup.gandi.answer(
        ("mailbox", "mailboxes"), [{**mail_samples.CURRENT_MAILBOX, "address": "ada@example.net"}]
    )

    moved = data(await call(setup, "mail_mailboxes", {"domain": LEGACY}))

    assert moved[0]["offer"] == "current"


async def test_the_app_tools_show_the_addresses_to_the_app_only(setup: Setup) -> None:
    mailboxes = data(await call(setup, "app_mail_mailboxes", {"domain": CURRENT}, app=True))
    detail = data(
        await call(
            setup,
            "app_mail_mailbox",
            {"domain": LEGACY, "mailbox": await reference(setup, LEGACY)},
            app=True,
        )
    )
    forwards = data(await call(setup, "app_mail_forwards", {"domain": CURRENT}, app=True))
    refused = await call(setup, "app_mail_mailboxes", {"domain": CURRENT})

    assert mailboxes[0]["address"] == "ada@example.com"
    assert mailboxes[0]["reference"] == await reference(setup, CURRENT)
    assert detail["aliases"] == ["ada.alias", "bob*"]
    assert detail["responder"]["message"] == "Back on Monday"
    assert forwards[0]["source"] == "sales@example.com"
    assert forwards[0]["destinations"] == ["bob@other.example.org", "ada@example.com"]
    assert error_text(refused).endswith(APP_ONLY.singular)


async def test_the_app_only_tools_are_hidden_from_the_model(setup: Setup) -> None:
    async with Client(setup.server, extensions=[McpAppsSupport()]) as session:
        listed = {tool.name: tool for tool in (await session.list_tools()).tools}

    model = [name for name in listed if name.startswith("mail_")]
    assert sorted(model) == sorted(
        {
            "mail_domains",
            "mail_domain",
            "mail_mailboxes",
            "mail_mailbox",
            "mail_forwards",
            "mail_slots",
            "mail_products",
            "mail_slot_quota",
        }
    )
    for name in model:
        annotations = listed[name].annotations
        assert annotations is not None
        assert annotations.read_only_hint
    for name in ("app_mail_mailboxes", "app_mail_mailbox", "app_mail_forwards"):
        meta = listed[name].meta or {}
        assert meta["ui"]["visibility"] == ["app"]


async def test_prices_quotas_and_slots(setup: Setup) -> None:
    products = data(await call(setup, "mail_products", {}))
    quotas = data(await call(setup, "mail_slot_quota", {}))
    current_slots = data(await call(setup, "mail_slots", {"domain": CURRENT}))
    legacy_slots = data(await call(setup, "mail_slots", {"domain": LEGACY}))

    assert products == [
        {
            "mailbox_type": "standard",
            "label": "Standard mailbox",
            "prices": [
                {
                    "duration_unit": "month",
                    "min_duration": 12,
                    "max_duration": 12,
                    "price_before_taxes": {"amount": "5.99", "currency": "EUR"},
                    "price_after_taxes": {"amount": "7.188", "currency": "EUR"},
                }
            ],
        }
    ]
    assert quotas[0]["annually"] == {"total": 2, "used": 1, "available": 1}
    assert current_slots == [
        {
            "slot_id": "01a844ec-e970-11f1-9045-00163e9a159d",
            "mailbox_type": "standard",
            "expires_at": "2027-11-26T08:04:29Z",
            "refundable": True,
            "refund": {"amount": "61.8", "currency": "EUR"},
        }
    ]
    assert legacy_slots == [
        {"slot_id": "123", "mailbox_type": "standard", "state": "inactive", "refundable": False}
    ]
