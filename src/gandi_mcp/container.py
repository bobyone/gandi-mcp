# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Dependency injection container: the single place where implementations are chosen."""

from dependency_injector import containers, providers

from gandi_mcp.accounts.account_service import AccountService
from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.gandi.gandi_organization_directory import GandiOrganizationDirectory
from gandi_mcp.accounts.gandi.gandi_token_issuer import GandiTokenIssuer
from gandi_mcp.accounts.gandi.gandi_token_verifier import GandiTokenVerifier
from gandi_mcp.accounts.organization_service import OrganizationService
from gandi_mcp.certificates.quotes.certificate_quote_request import CertificateQuoteRequest
from gandi_mcp.certificates.quotes.gandi.gandi_certificate_quote_provider import (
    GandiCertificateQuoteProvider,
)
from gandi_mcp.confirmation.channels.elicitation_channel import ElicitationChannel
from gandi_mcp.confirmation.channels.local_link_channel import LocalLinkChannel
from gandi_mcp.confirmation.confirmation_service import ConfirmationService
from gandi_mcp.confirmation.pending_confirmations import PendingConfirmations
from gandi_mcp.content.address_redactor import AddressRedactor
from gandi_mcp.content.certificate_redactor import CertificateRedactor
from gandi_mcp.content.long_text_filter import LongTextFilter
from gandi_mcp.content.organization_redactor import OrganizationRedactor
from gandi_mcp.content.secret_field_filter import SecretFieldFilter
from gandi_mcp.content.template_metadata_filter import TemplateMetadataFilter
from gandi_mcp.domains.contacts.contact_redactor import ContactRedactor
from gandi_mcp.domains.quotes.domain_quote_request import DomainQuoteRequest
from gandi_mcp.domains.quotes.gandi.gandi_domain_quote_provider import GandiDomainQuoteProvider
from gandi_mcp.files.local.local_work_directory import LocalWorkDirectory
from gandi_mcp.gandi.http.http_gandi_client import HttpGandiClient
from gandi_mcp.i18n.babel.babel_translator import BabelTranslator, default_locales_directory
from gandi_mcp.interaction.link_presenter import LinkPresenter
from gandi_mcp.interaction.system.system_browser import SystemBrowser
from gandi_mcp.livedns.zone_files.zone_file_service import ZoneFileService
from gandi_mcp.local_pages.starlette.starlette_local_page_server import (
    StarletteLocalPageServer,
)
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
from gandi_mcp.operations.certificate.certificate_download import CertificateDownloader
from gandi_mcp.operations.mail.mail_read_factory import MailReadFactory
from gandi_mcp.operations.mail.mail_services import MailServices
from gandi_mcp.operations.mail.mail_write_factory import MailWriteFactory
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.operations.order_executor import OrderExecutor
from gandi_mcp.operations.text_file_exporter import TextFileExporter
from gandi_mcp.preferences.json.json_preferences_store import JsonPreferencesStore
from gandi_mcp.protocol.app.accounts_app_tools import AccountsAppTools
from gandi_mcp.protocol.app.app_resource import load_app_html
from gandi_mcp.protocol.app.livedns_app_tools import LiveDnsAppTools
from gandi_mcp.protocol.app.mail_app_tools import MailAppTools
from gandi_mcp.protocol.app.organization_app_tools import OrganizationAppTools
from gandi_mcp.protocol.app.template_app_tools import TemplateAppTools
from gandi_mcp.protocol.error_presenter import ErrorPresenter
from gandi_mcp.protocol.server_factory import create_server
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.billing.billing_tools import BillingTools
from gandi_mcp.protocol.tools.certificates.certificate_order_tools import CertificateOrderTools
from gandi_mcp.protocol.tools.certificates.certificate_read_tools import CertificateReadTools
from gandi_mcp.protocol.tools.certificates.certificate_write_tools import (
    CertificateWriteTools,
)
from gandi_mcp.protocol.tools.domains.availability_tools import AvailabilityTools
from gandi_mcp.protocol.tools.domains.contact_tools import ContactTools
from gandi_mcp.protocol.tools.domains.domain_order_runner import DomainOrderRunner
from gandi_mcp.protocol.tools.domains.domain_settings_tools import DomainSettingsTools
from gandi_mcp.protocol.tools.domains.domains_tools import DomainsTools
from gandi_mcp.protocol.tools.domains.nameserver_tools import NameserverTools
from gandi_mcp.protocol.tools.domains.nameserver_write_tools import NameserverWriteTools
from gandi_mcp.protocol.tools.domains.order_tools import OrderTools
from gandi_mcp.protocol.tools.domains.redirection_tools import RedirectionTools
from gandi_mcp.protocol.tools.domains.redirection_write_tools import RedirectionWriteTools
from gandi_mcp.protocol.tools.domains.tag_tools import TagTools
from gandi_mcp.protocol.tools.domains.transfer_tools import TransferTools
from gandi_mcp.protocol.tools.domains.transfer_write_tools import TransferWriteTools
from gandi_mcp.protocol.tools.endpoint_tool_runner import EndpointToolRunner
from gandi_mcp.protocol.tools.livedns.domain_tools import LiveDnsDomainTools
from gandi_mcp.protocol.tools.livedns.record_read_tools import RecordReadTools
from gandi_mcp.protocol.tools.livedns.record_write_tools import RecordWriteTools
from gandi_mcp.protocol.tools.livedns.signing_key_tools import SigningKeyTools
from gandi_mcp.protocol.tools.livedns.snapshot_tools import SnapshotTools
from gandi_mcp.protocol.tools.livedns.verification_tools import VerificationTools
from gandi_mcp.protocol.tools.livedns.zone_tools import ZoneTools
from gandi_mcp.protocol.tools.livedns.zone_transfer_tools import ZoneTransferTools
from gandi_mcp.protocol.tools.mail.mail_read_tools import MailReadTools
from gandi_mcp.protocol.tools.mail.mail_write_tools import MailWriteTools
from gandi_mcp.protocol.tools.organization_tools import OrganizationTools
from gandi_mcp.protocol.tools.organizations.organization_resource_tools import (
    OrganizationResourceTools,
)
from gandi_mcp.protocol.tools.templates.template_tools import TemplateTools
from gandi_mcp.protocol.tools.web_hosting.web_hosting_tools import WebHostingTools
from gandi_mcp.quotes.composite.composite_quote_provider import CompositeQuoteProvider
from gandi_mcp.secrets.keyring.keyring_secret_store import KeyringSecretStore
from gandi_mcp.token_entry.token_entry_service import TokenEntryService
from gandi_mcp.token_entry.token_entry_sessions import TokenEntrySessions
from gandi_mcp.token_entry.token_submission import TokenSubmission


def user_agent(version: str) -> str:
    """Return the ``User-Agent`` sent to Gandi."""
    return f"gandi-mcp/{version}"


class ApplicationContainer(containers.DeclarativeContainer):
    """Wire the application; every component is a singleton of the container.

    Configuration keys (see ``gandi-mcp.example.toml`` and ``docs/architecture.md``):
        ``app.version`` (str, required): application version, set by the entry point.
        ``app.locale`` (str or None, required): system language, set by the entry point.
        ``preferences.path``, ``gandi.production_url``, ``gandi.sandbox_url``,
        ``gandi.timeout_seconds``, ``confirmation.timeout_seconds``,
        ``token_entry.timeout_seconds``, ``content.max_free_input``,
        ``files.work_directory``, ``files.max_zone_file_size``: validated by the entry
        point.
    """

    config = providers.Configuration(strict=True)

    translator = providers.Singleton(
        BabelTranslator, default_locales_directory(), config.app.locale
    )
    secret_store = providers.Singleton(KeyringSecretStore)
    preferences_store = providers.Singleton(JsonPreferencesStore, config.preferences.path)
    gandi_client = providers.Singleton(
        HttpGandiClient,
        base_urls=providers.Dict(
            {
                Environment.PRODUCTION: config.gandi.production_url,
                Environment.SANDBOX: config.gandi.sandbox_url,
            }
        ),
        timeout_seconds=config.gandi.timeout_seconds,
        user_agent=providers.Callable(user_agent, config.app.version),
    )
    token_verifier = providers.Singleton(GandiTokenVerifier, gandi_client)
    account_service = providers.Singleton(
        AccountService,
        preferences_store,
        secret_store,
        token_verifier,
        providers.Singleton(GandiTokenIssuer, gandi_client),
    )

    pending_confirmations = providers.Singleton(
        PendingConfirmations, config.confirmation.timeout_seconds
    )
    token_entry_sessions = providers.Singleton(
        TokenEntrySessions, config.token_entry.timeout_seconds
    )
    local_pages = providers.Singleton(
        StarletteLocalPageServer,
        pending_confirmations,
        token_entry_sessions,
        providers.Singleton(TokenSubmission, account_service),
        translator,
        page_timeout_seconds=providers.Callable(
            max, config.confirmation.timeout_seconds, config.token_entry.timeout_seconds
        ),
    )
    link_presenter = providers.Singleton(LinkPresenter, providers.Singleton(SystemBrowser))
    confirmation = providers.Singleton(
        ConfirmationService,
        providers.List(
            providers.Singleton(ElicitationChannel, translator),
            providers.Singleton(
                LocalLinkChannel, pending_confirmations, local_pages, link_presenter, translator
            ),
        ),
        pending_confirmations,
    )
    token_entry = providers.Singleton(
        TokenEntryService, token_entry_sessions, local_pages, link_presenter, translator
    )
    operation_executor = providers.Singleton(
        OperationExecutor, account_service, secret_store, gandi_client, confirmation
    )
    long_text_filter = providers.Singleton(LongTextFilter, config.content.max_free_input)
    contact_redactor = providers.Singleton(ContactRedactor)
    secret_field_filter = providers.Singleton(SecretFieldFilter)
    # Contacts and secrets first: the long text filter then sees the summarized data
    # (ADR 10), and a hidden secret never counts in the length of a text.
    result_filters = providers.List(contact_redactor, secret_field_filter, long_text_filter)
    address_redactor = providers.Singleton(AddressRedactor)
    error_presenter = providers.Singleton(ErrorPresenter, translator, long_text_filter)

    accounts_tools = providers.Singleton(
        AccountsTools, account_service, confirmation, token_entry, error_presenter, translator
    )
    endpoint_tool_runner = providers.Singleton(
        EndpointToolRunner,
        operation_executor,
        accounts_tools,
        result_filters,
    )
    organization_tool_runner = providers.Singleton(
        EndpointToolRunner,
        operation_executor,
        accounts_tools,
        providers.List(
            providers.Singleton(OrganizationRedactor), secret_field_filter, long_text_filter
        ),
    )

    template_tool_runner = providers.Singleton(
        EndpointToolRunner,
        operation_executor,
        accounts_tools,
        providers.List(providers.Singleton(TemplateMetadataFilter, long_text_filter)),
    )
    legacy_mail_gateway = providers.Singleton(LegacyMailGateway)
    current_mail_gateway = providers.Singleton(CurrentMailGateway)
    order_executor = providers.Singleton(
        OrderExecutor,
        account_service,
        secret_store,
        gandi_client,
        confirmation,
        quotes=providers.Singleton(
            CompositeQuoteProvider,
            providers.Dict(
                {
                    DomainQuoteRequest: providers.Singleton(GandiDomainQuoteProvider, gandi_client),
                    MailQuoteRequest: providers.Singleton(
                        GandiMailQuoteProvider, gandi_client, current_mail_gateway
                    ),
                    CertificateQuoteRequest: providers.Singleton(
                        GandiCertificateQuoteProvider, gandi_client
                    ),
                }
            ),
        ),
        translator=translator,
    )
    domain_order_runner = providers.Singleton(
        DomainOrderRunner, order_executor, accounts_tools, result_filters
    )
    work_directory = providers.Singleton(LocalWorkDirectory, config.files.work_directory)
    text_file_exporter = providers.Singleton(TextFileExporter, operation_executor, work_directory)
    zone_file_service = providers.Singleton(
        ZoneFileService, text_file_exporter, work_directory, config.files.max_zone_file_size
    )
    organization_service = providers.Singleton(
        OrganizationService,
        account_service,
        secret_store,
        providers.Singleton(GandiOrganizationDirectory, gandi_client),
    )
    # Mail (ADR 19, ADR 20): one core for both offers; the model view and the
    # address filter keep every address from the model.
    mail_gateway_selector = providers.Singleton(
        MailGatewaySelector,
        providers.Singleton(GandiMailOfferResolver),
        providers.List(legacy_mail_gateway, current_mail_gateway),
    )
    mail_reference_codec = providers.Singleton(HmacMailReferenceCodec, secret_store)
    mail_services = providers.Singleton(
        MailServices,
        mail_gateway_selector,
        mail_reference_codec,
        providers.Singleton(MailReferenceResolver, mail_gateway_selector, mail_reference_codec),
    )
    mail_filters = providers.List(address_redactor, secret_field_filter, long_text_filter)
    mail_tool_runner = providers.Singleton(
        EndpointToolRunner, operation_executor, accounts_tools, mail_filters
    )
    mail_order_runner = providers.Singleton(
        DomainOrderRunner, order_executor, accounts_tools, mail_filters
    )
    mail_write_factory = providers.Singleton(MailWriteFactory, account_service, mail_services)
    # Certificates (ADR 25): contacts and PEM texts never reach the model.
    certificate_filters = providers.List(
        providers.Singleton(CertificateRedactor), secret_field_filter, long_text_filter
    )
    certificate_tool_runner = providers.Singleton(
        EndpointToolRunner, operation_executor, accounts_tools, certificate_filters
    )
    certificate_order_runner = providers.Singleton(
        DomainOrderRunner, order_executor, accounts_tools, certificate_filters
    )
    certificate_downloader = providers.Singleton(
        CertificateDownloader, operation_executor, work_directory, text_file_exporter
    )

    tool_modules = providers.List(
        accounts_tools,
        providers.Singleton(OrganizationTools, organization_service, accounts_tools),
        providers.Singleton(BillingTools, endpoint_tool_runner),
        providers.Singleton(OrganizationResourceTools, organization_tool_runner),
        providers.Singleton(TemplateTools, template_tool_runner),
        providers.Singleton(WebHostingTools, endpoint_tool_runner),
        providers.Singleton(AvailabilityTools, endpoint_tool_runner),
        providers.Singleton(DomainsTools, endpoint_tool_runner),
        providers.Singleton(NameserverTools, endpoint_tool_runner),
        providers.Singleton(RedirectionTools, endpoint_tool_runner),
        providers.Singleton(TransferTools, endpoint_tool_runner),
        providers.Singleton(OrderTools, domain_order_runner),
        providers.Singleton(ContactTools, endpoint_tool_runner),
        providers.Singleton(DomainSettingsTools, endpoint_tool_runner),
        providers.Singleton(NameserverWriteTools, endpoint_tool_runner),
        providers.Singleton(RedirectionWriteTools, endpoint_tool_runner),
        providers.Singleton(TagTools, endpoint_tool_runner),
        providers.Singleton(TransferWriteTools, endpoint_tool_runner),
        providers.Singleton(LiveDnsDomainTools, endpoint_tool_runner),
        providers.Singleton(RecordReadTools, endpoint_tool_runner),
        providers.Singleton(RecordWriteTools, endpoint_tool_runner),
        providers.Singleton(VerificationTools, endpoint_tool_runner),
        providers.Singleton(ZoneTools, endpoint_tool_runner, zone_file_service, accounts_tools),
        providers.Singleton(SnapshotTools, endpoint_tool_runner, zone_file_service, accounts_tools),
        providers.Singleton(SigningKeyTools, endpoint_tool_runner),
        providers.Singleton(
            ZoneTransferTools, endpoint_tool_runner, text_file_exporter, accounts_tools
        ),
        providers.Singleton(
            MailReadTools,
            mail_tool_runner,
            providers.Singleton(
                MailReadFactory, account_service, mail_services, providers.Singleton(MailModelView)
            ),
        ),
        providers.Singleton(
            CertificateReadTools,
            certificate_tool_runner,
            accounts_tools,
            work_directory,
            certificate_downloader,
            text_file_exporter,
        ),
        providers.Singleton(CertificateWriteTools, certificate_tool_runner, work_directory),
        providers.Singleton(
            CertificateOrderTools,
            certificate_order_runner,
            work_directory,
            orders_enabled=config.features.certificate_orders,
        ),
        providers.Singleton(
            MailWriteTools,
            mail_tool_runner,
            mail_order_runner,
            mail_write_factory,
            orders_enabled=config.features.mail_orders,
        ),
    )

    accounts_app_tools = providers.Singleton(
        AccountsAppTools,
        account_service,
        accounts_tools,
        translator,
        providers.Callable(load_app_html),
    )

    # The App gets the full values of the records (ADR 16): no long text filter, and
    # its results never reach the model.
    app_tool_runner = providers.Singleton(
        EndpointToolRunner,
        operation_executor,
        accounts_tools,
        providers.List(secret_field_filter),
    )
    livedns_app_tools = providers.Singleton(LiveDnsAppTools, app_tool_runner, accounts_tools)
    # The "Mailboxes" screen shows the addresses (ADR 20): App view, no address filter.
    mail_app_tools = providers.Singleton(
        MailAppTools,
        app_tool_runner,
        accounts_tools,
        providers.Singleton(
            MailReadFactory, account_service, mail_services, providers.Singleton(MailAppView)
        ),
        mail_write_factory,
    )
    # The "Organizations" screen shows the details (ADR 28): no organization redactor.
    organization_app_tools = providers.Singleton(
        OrganizationAppTools, app_tool_runner, accounts_tools
    )

    server = providers.Singleton(
        create_server,
        version=config.app.version,
        tool_modules=tool_modules,
        app_modules=providers.List(
            accounts_app_tools,
            livedns_app_tools,
            mail_app_tools,
            organization_app_tools,
            providers.Singleton(TemplateAppTools, app_tool_runner, accounts_tools),
        ),
        closers=providers.List(gandi_client.provided.close, local_pages.provided.close),
    )
