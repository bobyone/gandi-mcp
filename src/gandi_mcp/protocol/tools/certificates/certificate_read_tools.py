# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Model tools reading the Gandi certificates; contacts never reach the model (ADR 25)."""

from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import CertificateName, certificate_names
from gandi_mcp.certificates.certificate_status import CertificateStatus
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.files.work_directory import WorkDirectory
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.certificate.certificate_download import CertificateDownloader
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.text_file_exporter import TextFileExporter
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.accounts_tools import AccountsTools
from gandi_mcp.protocol.tools.certificates.certificate_parameters import (
    NO_CONTACT,
    CertificateIdParameter,
    CsrFileParameter,
    DcvMethodParameter,
    NamesParameter,
    PackageParameter,
    TargetFileParameter,
    read_csr,
)
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    READ_ONLY,
    AccountParameter,
    EndpointToolRunner,
    PageParameter,
    PerPageParameter,
    add_read_tool,
)
from gandi_mcp.protocol.tools.livedns.livedns_parameters import (
    OverwriteParameter,
    SharingIdParameter,
    exported,
    sharing_id,
)

StatusParameter = Annotated[
    Literal["pending", "valid", "revoked", "replaced", "replaced_rev", "expired"] | None,
    Field(default=None, description="Only the certificates of this status."),
]
SortParameter = Annotated[
    Literal[
        "created_at",
        "-created_at",
        "updated_at",
        "-updated_at",
        "started_at",
        "-started_at",
        "ends_at",
        "-ends_at",
        "subscription_ends_at",
        "-subscription_ends_at",
    ],
    Field(description="Sort order; a leading - reverses it."),
]
NameFilterParameter = Annotated[
    str | None,
    Field(default=None, description="A name, e.g. example.com or *.example.com.", max_length=253),
]
COUNT_FILTER = Annotated[int | None, Field(default=None, ge=1, le=1000)]
TOOLS = {
    "certificate_list": (
        "List the certificates",
        "List the SSL certificates of the account: common name, alternative names, "
        "package, status, step, dates, DCV method, renewable and reissuable flags.",
    ),
    "certificate_details": ("Show a certificate", "Show one SSL certificate."),
    "certificate_packages": (
        "List the certificate packages",
        "List the certificate packages Gandi offers: provider, most names, wildcard, "
        "warranty. Gandi gives no price here.",
    ),
    "certificate_package": ("Show a certificate package", "Show one certificate package."),
    "certificate_dcv_parameters": (
        "Prepare the validation of a certificate",
        "Give what to publish to prove control of the names of a planned certificate "
        "(DNS records, file, email addresses), from its CSR file (required by Gandi), "
        "with optional alternative names. Changes nothing at Gandi.",
    ),
    "certificate_dcv_details": (
        "Show the validation of a certificate",
        "Give what to publish to prove control of the names of an existing certificate, "
        "optionally for another DCV method or a new CSR file. Changes nothing at Gandi.",
    ),
    "certificate_tags": ("List the tags of a certificate", "List the tags of a certificate."),
}
DOWNLOAD = (
    "Download a certificate",
    "Write a certificate (PEM) and its intermediate certificate to files of the gandi-mcp "
    "work directory; the result gives the file names only. Only when the user asks for "
    "the files.",
)
INTERMEDIATE = (
    "Download an intermediate certificate",
    "Write the intermediate certificate of a certificate type and provider to a file of "
    "the gandi-mcp work directory.",
)


def _query_name(text: str | None) -> str | None:
    return CertificateName(text).value if text else None


class CertificateReadTools(ToolModule):
    """The reads of the certificates, packages, DCV parameters and tags, and the
    downloads to the work directory."""

    def __init__(
        self,
        runner: EndpointToolRunner,
        accounts: AccountsTools,
        work_directory: WorkDirectory,
        downloader: CertificateDownloader,
        exporter: TextFileExporter,
    ) -> None:
        """``runner`` must hide the certificate contacts and PEM texts (ADR 25)."""
        self._runner = runner
        self._accounts = accounts
        self._work_directory = work_directory
        self._downloader = downloader
        self._exporter = exporter

    def register(self, server: MCPServer) -> None:
        for function, endpoint in (
            (self.certificate_list, endpoints.CERTIFICATES),
            (self.certificate_details, endpoints.CERTIFICATE),
            (self.certificate_packages, endpoints.PACKAGES),
            (self.certificate_package, endpoints.PACKAGE),
            (self.certificate_dcv_parameters, endpoints.DCV_PARAMETERS),
            (self.certificate_dcv_details, endpoints.CERTIFICATE_DCV_PARAMETERS),
            (self.certificate_tags, endpoints.TAGS),
        ):
            title, description = TOOLS[endpoint.name]
            add_read_tool(server, function, endpoint, title, description + NO_CONTACT)
        server.add_tool(
            self.certificate_download,
            name="certificate_download",
            title=DOWNLOAD[0],
            description=DOWNLOAD[1],
            annotations=READ_ONLY,
        )
        add_read_tool(
            server,
            self.certificate_intermediate_download,
            endpoints.INTERMEDIATE,
            *INTERMEDIATE,
        )

    async def certificate_list(
        self,
        ctx: Context[Any, Any],
        *,
        status: StatusParameter = None,
        common_name: NameFilterParameter = None,
        covered_name: NameFilterParameter = None,
        package: Annotated[str | None, Field(default=None, max_length=64)] = None,
        sort_by: SortParameter = "ends_at",
        page: PageParameter = 1,
        per_page: PerPageParameter = 25,
        organization_id: SharingIdParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """List the certificates."""
        return await self._runner.read(
            ctx,
            endpoints.CERTIFICATES,
            account,
            query=lambda: {
                "status": CertificateStatus.parse(status).value if status else None,
                "cn": _query_name(common_name),
                "covered_cn": _query_name(covered_name),
                "package": PackageName(package).value if package else None,
                "sort_by": sort_by,
                "sharing_id": sharing_id(organization_id),
            },
            page=(page, per_page),
        )

    async def certificate_details(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Show a certificate."""
        return await self._runner.read(
            ctx,
            endpoints.CERTIFICATE,
            account,
            lambda: {"certificate": CertificateId(certificate_id).value},
        )

    async def certificate_packages(
        self,
        ctx: Context[Any, Any],
        *,
        wildcard: Annotated[bool | None, Field(default=None)] = None,
        min_domains: COUNT_FILTER = None,
        max_domains: COUNT_FILTER = None,
        page: PageParameter = 1,
        per_page: PerPageParameter = 100,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """List the certificate packages."""
        return await self._runner.read(
            ctx,
            endpoints.PACKAGES,
            account,
            query=lambda: {
                "wildcard": wildcard,
                "min_domains": min_domains,
                "max_domains": max_domains,
            },
            page=(page, per_page),
        )

    async def certificate_package(
        self, package: PackageParameter, ctx: Context[Any, Any], account: AccountParameter = None
    ) -> dict[str, Any]:
        """Show a certificate package."""
        return await self._runner.read(
            ctx, endpoints.PACKAGE, account, lambda: {"package": PackageName(package).value}
        )

    async def certificate_dcv_parameters(
        self,
        ctx: Context[Any, Any],
        *,
        csr_file: CsrFileParameter = None,
        names: NamesParameter = None,
        package: Annotated[str | None, Field(default=None, max_length=64)] = None,
        dcv_method: DcvMethodParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Give the DCV parameters of a planned certificate."""

        async def operation() -> EndpointOperation:
            # Gandi refuses this route without a CSR, even with a common name
            # (production, 2026-11-29), although its reference makes every field optional.
            csr = await read_csr(self._work_directory, csr_file)
            if csr is None:
                raise InvalidCertificateInputError("a CSR file is required")
            body: dict[str, JsonValue] = {"csr": csr.pem}
            if names:
                body["altnames"] = [name.value for name in certificate_names(names)]
            if package:
                body["package"] = PackageName(package).value
            if dcv_method:
                body["dcv_method"] = DcvMethod.parse(dcv_method).value
            return EndpointOperation(endpoints.DCV_PARAMETERS, {}, body=body)

        return await self._runner.read_operation(ctx, operation, account)

    async def certificate_dcv_details(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        dcv_method: DcvMethodParameter = None,
        csr_file: CsrFileParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Give the DCV parameters of a certificate."""

        async def operation() -> EndpointOperation:
            path = {"certificate": CertificateId(certificate_id).value}
            csr = await read_csr(self._work_directory, csr_file)
            body: dict[str, JsonValue] = {}
            if csr is not None:
                body["csr"] = csr.pem
            if dcv_method:
                body["dcv_method"] = DcvMethod.parse(dcv_method).value
            return EndpointOperation(endpoints.CERTIFICATE_DCV_PARAMETERS, path, body=body)

        return await self._runner.read_operation(ctx, operation, account)

    async def certificate_tags(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """List the tags of a certificate."""
        return await self._runner.read(
            ctx,
            endpoints.TAGS,
            account,
            lambda: {"certificate": CertificateId(certificate_id).value},
        )

    async def certificate_download(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        file: TargetFileParameter = None,
        chain_file: TargetFileParameter = None,
        overwrite: OverwriteParameter = False,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Write a certificate and its intermediate certificate to files."""

        async def run() -> dict[str, Any]:
            downloaded = await self._downloader.download(
                CertificateId(certificate_id),
                AccountName(account) if account is not None else None,
                self._accounts.context(ctx),
                file=file,
                chain_file=chain_file,
                overwrite=overwrite,
            )
            result = exported(downloaded.certificate)
            if downloaded.chain is not None:
                result["chain_file"] = downloaded.chain.relative_path
            return result

        return await self._accounts.guard(run)

    async def certificate_intermediate_download(
        self,
        certificate_type: Annotated[
            Literal["cert_std", "cert_pro"], Field(description="Type of certificate.")
        ],
        file: Annotated[
            str,
            Field(
                description="File to write, relative to the gandi-mcp work directory.",
                min_length=1,
                max_length=255,
            ),
        ],
        ctx: Context[Any, Any],
        *,
        provider: Annotated[
            Literal["Sectigo", "Digicert"] | None,
            Field(default=None, description="Certificate authority."),
        ] = None,
        overwrite: OverwriteParameter = False,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Write an intermediate certificate to a file."""

        async def run() -> dict[str, Any]:
            written, _ = await self._exporter.export(
                EndpointOperation(
                    endpoints.INTERMEDIATE, {"type": certificate_type}, {"provider": provider}
                ),
                AccountName(account) if account is not None else None,
                self._accounts.context(ctx),
                file,
                overwrite=overwrite,
            )
            return exported(written)

        return await self._accounts.guard(run)
