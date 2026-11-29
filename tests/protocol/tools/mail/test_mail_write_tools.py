# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Protocol tests of the mail write and order tools and their app-only versions.

The whole stack runs over doubles of the Gandi client, the keyring and the
preferences; the user answers the confirmations on the (simulated) local page.
"""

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
from gandi_mcp.confirmation.channels.elicitation_channel import ElicitationChannel
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.pending_confirmations import PendingConfirmations
from gandi_mcp.confirmation.private.private_value import PrivateValue
from gandi_mcp.content.address_redactor import AddressRedactor
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.content.secret_field_filter import SecretFieldFilter
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.mail.gandi.current.current_mail_gateway import CurrentMailGateway
from gandi_mcp.mail.gandi.gandi_mail_offer_resolver import GandiMailOfferResolver
from gandi_mcp.mail.gandi.legacy.legacy_mail_gateway import LegacyMailGateway
from gandi_mcp.mail.hmac.hmac_mail_reference_codec import HmacMailReferenceCodec
from gandi_mcp.mail.mail_gateway_selector import MailGatewaySelector
from gandi_mcp.mail.mail_reference_resolver import MailReferenceResolver
from gandi_mcp.mail.quotes.gandi.gandi_mail_quote_provider import GandiMailQuoteProvider
from gandi_mcp.mail.quotes.mail_quote_request import MailQuoteRequest
from gandi_mcp.mail.views.mail_app_view import MailAppView
from gandi_mcp.mail.views.mail_model_view import MailModelView
from gandi_mcp.operations.mail.mail_read_factory import MailReadFactory
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write_factory import MailWriteFactory
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.operations.order_executor import OrderExecutor
from gandi_mcp.protocol.app.mail_app_tools import MailAppTools
from gandi_mcp.protocol.error_presenter import (
    ADDRESS_IN_USE,
    APP_ONLY,
    LEGACY_ORDER,
    NO_FREE_SLOT,
    OFFER_OPERATION,
    READ_ONLY,
    SLOT_NOT_REFUNDABLE,
    ErrorPresenter,
)
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.domains.domain_order_runner import DomainOrderRunner
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.mail.mail_read_tools import MailReadTools
from gandi_mcp.protocol.tools.mail.mail_write_tools import MailWriteTools
from gandi_mcp.quotes.composite.composite_quote_provider import CompositeQuoteProvider
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken
from gandi_mcp.secrets.secret_value import SecretValue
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
from tests.protocol.tools.mail.test_mail_read_tools import AppResource

pytestmark = pytest.mark.anyio

TOKEN = PersonalAccessToken("pat_sandbox_0123456789")
CURRENT, LEGACY = mail_samples.CURRENT_DOMAIN, mail_samples.LEGACY_DOMAIN
WRITE_TOOLS = {
    "mail_mailbox_create",
    "mail_mailbox_aliases_set",
    "mail_mailbox_responder_set",
    "mail_mailbox_autorenew_set",
    "mail_mailbox_password_set",
    "mail_mailbox_delete",
    "mail_mailbox_purge",
    "mail_forward_create",
    "mail_forward_update",
    "mail_forward_delete",
    "mail_slot_refund",
    "mail_dns_validate",
    "mail_settings_set",
    "mail_mailbox_renew",
    "mail_slot_purchase",
}
APP_WRITE_TOOLS = {
    "app_mail_mailbox_create",
    "app_mail_mailbox_aliases_set",
    "app_mail_mailbox_responder_set",
    "app_mail_mailbox_password_set",
    "app_mail_forward_create",
    "app_mail_forward_update",
}


@dataclass
class Setup:
    server: Any
    accounts: AccountService
    gandi: RoutedGandiClient
    pending: PendingConfirmations
    page: FakeConfirmationPage


@pytest.fixture
async def setup() -> Setup:
    secrets, verifier = InMemorySecretStore(), StubTokenVerifier()
    verifier.accept(Environment.SANDBOX, TOKEN)
    accounts = AccountService(InMemoryPreferencesStore(), secrets, verifier)
    await accounts.add(AccountDraft(AccountName("Perso"), Environment.SANDBOX), TOKEN)
    translator, presenter = SourceTranslator(), LinkPresenter(FakeBrowser())
    pending, page = PendingConfirmations(300), FakeConfirmationPage()
    confirmation = ConfirmationService(
        [ElicitationChannel(translator), LocalLinkChannel(pending, page, presenter, translator)],
        pending,
    )
    tools = AccountsTools(
        accounts,
        confirmation,
        TokenEntryService(TokenEntrySessions(600), FakeTokenEntryPage(), presenter, translator),
        ErrorPresenter(translator, LongTextFilter(280)),
        translator,
    )
    gandi = RoutedGandiClient(accept_writes=True)
    mail_samples.current(gandi)
    mail_samples.legacy(gandi)
    current = CurrentMailGateway()
    selector = MailGatewaySelector(GandiMailOfferResolver(), [LegacyMailGateway(), current])
    codec = HmacMailReferenceCodec(secrets)
    services = MailServices(selector, codec, MailReferenceResolver(selector, codec))
    filters = [AddressRedactor(), SecretFieldFilter(), LongTextFilter(280)]
    executor = OperationExecutor(accounts, secrets, gandi, confirmation)
    orders = OrderExecutor(
        accounts,
        secrets,
        gandi,
        confirmation,
        quotes=CompositeQuoteProvider({MailQuoteRequest: GandiMailQuoteProvider(gandi, current)}),
        translator=translator,
    )
    writes = MailWriteFactory(accounts, services)
    model_runner = EndpointToolRunner(executor, tools, filters)
    modules = [
        MailReadTools(model_runner, MailReadFactory(accounts, services, MailModelView())),
        MailWriteTools(
            model_runner,
            DomainOrderRunner(orders, tools, filters),
            writes,
            orders_enabled=True,
        ),
    ]
    app_modules = [
        AppResource(),
        MailAppTools(
            EndpointToolRunner(executor, tools, [SecretFieldFilter()]),
            tools,
            MailReadFactory(accounts, services, MailAppView()),
            writes,
        ),
    ]
    server = create_server("1.0.0", modules, app_modules=app_modules)
    return Setup(server, accounts, gandi, pending, page)


def structured(result: types.CallToolResult) -> dict[str, Any]:
    assert not result.is_error, result.content
    assert isinstance(result.structured_content, dict)
    return result.structured_content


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


async def confirmed(
    setup: Setup,
    name: str,
    arguments: dict[str, Any],
    secret: str | None = None,
    **private: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Call, answer on the local page with the typed values, then call again."""
    first = structured(await call(setup, name, arguments))
    assert first["status"] == "confirmation_pending"
    identifier = first["confirmation_id"]
    setup.pending.answer(
        identifier,
        True,
        SecretValue(secret) if secret is not None else None,
        private_values={
            key: PrivateValue(value, 30_000, multiline=True) for key, value in private.items()
        },
    )
    second = structured(await call(setup, name, {**arguments, "confirmation_id": identifier}))
    return first, second


async def mailbox_reference(setup: Setup) -> str:
    listed = structured(await call(setup, "mail_mailboxes", {"domain": CURRENT}))
    return str(listed["untrusted_data"][0]["reference"])


def sent(setup: Setup, method: str) -> list[tuple[tuple[str, ...], Any, bool]]:
    return [(path, body, dry) for verb, path, body, dry in setup.gandi.sent if verb == method]


async def test_the_write_tools_are_annotated_and_the_app_ones_hidden(setup: Setup) -> None:
    async with Client(setup.server, extensions=[McpAppsSupport()]) as session:
        listed = {tool.name: tool for tool in (await session.list_tools()).tools}

    assert set(listed) >= WRITE_TOOLS
    for name in WRITE_TOOLS:
        annotations = listed[name].annotations
        assert annotations is not None
        assert annotations.read_only_hint is False
    for name in ("mail_mailbox_delete", "mail_forward_delete", "mail_slot_refund"):
        hints = listed[name].annotations
        assert hints is not None
        assert hints.destructive_hint
    for name in APP_WRITE_TOOLS:
        meta = listed[name].meta or {}
        assert meta["ui"]["visibility"] == ["app"]
    assert "password" not in json.dumps(listed["mail_mailbox_create"].input_schema)


async def test_the_mail_orders_are_hidden_behind_their_feature_flag() -> None:
    unused: Any = None
    server = create_server("1.0.0", [MailWriteTools(unused, unused, unused)])

    async with Client(server) as session:
        listed = {tool.name for tool in (await session.list_tools()).tools}

    assert listed == WRITE_TOOLS - {"mail_mailbox_renew", "mail_slot_purchase"}


async def test_a_mailbox_is_created_without_its_address_nor_password_reaching_the_model(
    setup: Setup,
) -> None:
    first, second = await confirmed(
        setup,
        "mail_mailbox_create",
        {"domain": CURRENT, "mailbox_type": "standard"},
        "Secret-123",
        local_part="bob",
        aliases="bobby",
    )

    shown = json.dumps([first, second])
    assert second["status"] == "done"
    assert second["untrusted_data"]["mailbox"].startswith("mbx-")
    for private in ("bob", "Secret-123"):
        assert private not in shown
    body = sent(setup, "POST")[-1][1]
    assert body["email"] == "bob@example.com"
    assert body["password"] == "Secret-123"
    assert body["aliases"] == ["bobby"]
    assert len(setup.page.opened[-1].request.inputs) == 3


async def test_a_creation_without_a_free_slot_or_on_a_used_address_is_explained(
    setup: Setup,
) -> None:
    no_slot = await call(
        setup,
        "mail_mailbox_create",
        {"domain": CURRENT, "mailbox_type": "standard", "duration_months": 1},
    )
    assert NO_FREE_SLOT.singular in error_text(no_slot)

    first = structured(
        await call(setup, "mail_mailbox_create", {"domain": CURRENT, "mailbox_type": "standard"})
    )
    setup.pending.answer(
        first["confirmation_id"],
        True,
        SecretValue("Secret-123"),
        private_values={"local_part": PrivateValue("ada", 64)},
    )
    used = await call(
        setup,
        "mail_mailbox_create",
        {
            "domain": CURRENT,
            "mailbox_type": "standard",
            "confirmation_id": first["confirmation_id"],
        },
    )
    assert ADDRESS_IN_USE.singular in error_text(used)
    assert "ada@" not in error_text(used)
    assert sent(setup, "POST") == []


async def test_a_deletion_shows_the_address_on_the_local_page_only(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)

    first, second = await confirmed(
        setup, "mail_mailbox_delete", {"domain": CURRENT, "mailbox": mailbox}
    )

    request = setup.page.opened[-1].request
    assert request.private_description
    assert request.description.params["address"] == "ada@example.com"
    assert "ada@" not in json.dumps([first, second])
    assert second["untrusted_data"] == {"reference": mailbox}
    assert sent(setup, "DELETE") == [(("mailbox", "mailboxes", "ada@example.com"), None, False)]


async def test_a_password_is_typed_on_the_page_or_given_by_the_app_only(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)
    arguments = {"domain": CURRENT, "mailbox": mailbox}

    _, done = await confirmed(setup, "mail_mailbox_password_set", arguments, "Secret-123")
    refused = await call(
        setup, "app_mail_mailbox_password_set", {**arguments, "password": "Other-456"}
    )
    given = await call(
        setup, "app_mail_mailbox_password_set", {**arguments, "password": "Other-456"}, app=True
    )

    assert done["status"] == "done"
    assert APP_ONLY.singular in error_text(refused)
    assert structured(given)["status"] == "done"
    bodies = [body for _, body, _ in sent(setup, "PATCH")]
    assert bodies == [{"password": "Secret-123"}, {"password": "Other-456"}]
    assert "Other-456" not in json.dumps(structured(given))


async def test_a_responder_message_never_goes_through_the_model(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)
    arguments = {
        "domain": CURRENT,
        "mailbox": mailbox,
        "activated": True,
        "starts_at": "2026-12-24T18:00:00Z",
    }

    first, second = await confirmed(
        setup, "mail_mailbox_responder_set", arguments, message="Back in January"
    )

    assert "Back in January" not in json.dumps([first, second])
    body = sent(setup, "PATCH")[-1][1]
    assert body == {
        "responder": {
            "activated": True,
            "message": "Back in January",
            "starts_at": "2026-12-24T18:00:00Z",
        }
    }


async def test_a_renewal_is_checked_quoted_and_confirmed(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)
    arguments = {"domain": CURRENT, "mailbox": mailbox, "duration_months": 12}

    first, second = await confirmed(setup, "mail_mailbox_renew", arguments)

    assert second["status"] == "ordered"
    request = setup.page.opened[-1].request
    assert request.private_description
    assert request.description.params["address"] == "ada@example.com"
    assert "ada@" not in json.dumps([first, second])
    renewals = [item for item in sent(setup, "POST") if item[0][-1] == "renew"]
    assert [dry for _, _, dry in renewals] == [True, False]
    assert renewals[-1][1] == {"duration": 12}


async def test_the_legacy_offer_orders_nothing_and_purges(setup: Setup) -> None:
    purchase = await call(
        setup,
        "mail_slot_purchase",
        {"domain": LEGACY, "mailbox_type": "standard", "duration_months": 12},
    )
    validation = await call(setup, "mail_dns_validate", {"domain": LEGACY})
    listed = structured(await call(setup, "mail_mailboxes", {"domain": LEGACY}))
    mailbox = listed["untrusted_data"][0]["reference"]
    _, purged = await confirmed(setup, "mail_mailbox_purge", {"domain": LEGACY, "mailbox": mailbox})

    assert LEGACY_ORDER.singular in error_text(purchase)
    assert OFFER_OPERATION.singular in error_text(validation)
    assert purged["status"] == "done"
    assert sent(setup, "DELETE")[-1][0][-1] == "contents"


async def test_the_app_turns_a_responder_off_without_erasing_its_message(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)

    result = await call(
        setup,
        "app_mail_mailbox_responder_set",
        {"domain": CURRENT, "mailbox": mailbox, "activated": False},
        app=True,
    )

    assert structured(result)["status"] == "done"
    [(_, body, _)] = sent(setup, "PATCH")
    assert body == {"responder": {"activated": False}}


async def test_mail_forwards_are_managed_with_typed_or_given_values(setup: Setup) -> None:
    _, created = await confirmed(
        setup,
        "mail_forward_create",
        {"domain": CURRENT},
        source="info",
        destinations="a@b.org\nc@d.org",
    )
    forward = created["untrusted_data"]["mail_forward"]
    app_created = await call(
        setup,
        "app_mail_forward_create",
        {"domain": CURRENT, "source": "team", "destinations": ["e@f.org"]},
        app=True,
    )

    assert forward.startswith("fwd-")
    assert structured(app_created)["status"] == "done"
    bodies = [body for path, body, _ in sent(setup, "POST") if path == ("mailbox", "forwards")]
    assert bodies == [
        {"source": "info@example.com", "destinations": ["a@b.org", "c@d.org"]},
        {"source": "team@example.com", "destinations": ["e@f.org"]},
    ]
    assert "a@b.org" not in json.dumps(created)


async def test_plain_writes_ask_no_confirmation(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)

    autorenew = structured(
        await call(
            setup,
            "mail_mailbox_autorenew_set",
            {"domain": CURRENT, "mailbox": mailbox, "activated": True, "duration_months": 1},
        )
    )
    validation = structured(
        await call(setup, "mail_dns_validate", {"domain": CURRENT, "records": ["spf"]})
    )

    assert autorenew["status"] == validation["status"] == "done"
    assert sent(setup, "PATCH")[-1][1] == {"autorenew": {"activated": True, "duration": 1}}
    assert sent(setup, "POST")[-1][1] == {"records_to_validate": ["spf"]}
    assert setup.page.opened == []


async def test_every_model_and_app_write_reaches_gandi(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)
    forwards = structured(await call(setup, "mail_forwards", {"domain": CURRENT}))
    forward = forwards["untrusted_data"][0]["reference"]
    legacy = structured(await call(setup, "mail_mailboxes", {"domain": LEGACY}))
    legacy_mailbox = legacy["untrusted_data"][0]["reference"]
    target = {"domain": CURRENT, "mailbox": mailbox}

    await confirmed(setup, "mail_mailbox_aliases_set", target, aliases="info")
    await confirmed(
        setup,
        "mail_forward_update",
        {"domain": CURRENT, "mail_forward": forward},
        destinations="z@y.org",
    )
    await confirmed(setup, "mail_forward_delete", {"domain": CURRENT, "mail_forward": forward})
    refund = {"domain": LEGACY, "slot": "123"}
    pending = structured(await call(setup, "mail_slot_refund", refund))
    setup.pending.answer(pending["confirmation_id"], True)
    refused = await call(
        setup, "mail_slot_refund", {**refund, "confirmation_id": pending["confirmation_id"]}
    )
    assert SLOT_NOT_REFUNDABLE.singular in error_text(refused)
    await confirmed(setup, "mail_settings_set", {"domain": LEGACY, "antispam": "inactive"})
    await confirmed(setup, "mail_mailbox_delete", {"domain": LEGACY, "mailbox": legacy_mailbox})
    for name, arguments in (
        ("app_mail_mailbox_aliases_set", {**target, "aliases": ["sales2"]}),
        ("app_mail_mailbox_responder_set", {**target, "activated": True, "message": "Away"}),
        (
            "app_mail_forward_update",
            {"domain": CURRENT, "mail_forward": forward, "destinations": ["q@r.org"]},
        ),
        (
            "app_mail_mailbox_create",
            {
                "domain": CURRENT,
                "mailbox_type": "standard",
                "local_part": "eve",
                "password": "Secret-123",
            },
        ),
    ):
        assert structured(await call(setup, name, arguments, app=True))["status"] == "done", name

    methods = [verb for verb, *_ in setup.gandi.sent if verb != "GET"]
    assert methods.count("PATCH") == 4
    assert methods.count("PUT") == 2
    assert methods.count("DELETE") == 2


async def test_a_read_only_account_changes_no_mail(setup: Setup) -> None:
    mailbox = await mailbox_reference(setup)
    await setup.accounts.update(AccountName("Perso"), read_only=True)
    target = {"domain": CURRENT, "mailbox": mailbox}

    for name, arguments, app in (
        ("mail_mailbox_delete", target, False),
        ("mail_mailbox_autorenew_set", {**target, "activated": False}, False),
        ("mail_mailbox_renew", {**target, "duration_months": 1}, False),
        (
            "mail_slot_purchase",
            {"domain": CURRENT, "mailbox_type": "standard", "duration_months": 12},
            False,
        ),
        ("app_mail_mailbox_password_set", {**target, "password": "Secret-123"}, True),
    ):
        assert READ_ONLY.singular in error_text(await call(setup, name, arguments, app=app)), name

    assert [verb for verb, *_ in setup.gandi.sent if verb != "GET"] == []
    assert setup.page.opened == []
