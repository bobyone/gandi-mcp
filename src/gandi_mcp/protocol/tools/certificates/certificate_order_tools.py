# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Model tools ordering and renewing certificates, behind their feature flag (ADR 24)."""

from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context

from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import certificate_names
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.files.work_directory import WorkDirectory
from gandi_mcp.operations.certificate.billable.certificate_order import CertificateOrder
from gandi_mcp.operations.certificate.billable.certificate_renewal import CertificateRenewal
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.certificates.certificate_parameters import (
    CertificateIdParameter,
    CsrFileParameter,
    DcvMethodParameter,
    NamesParameter,
    PackageParameter,
    read_csr,
)
from gandi_mcp.protocol.tools.domains.domain_order_runner import (
    BILLABLE,
    DomainOrderRunner,
    PayingOrganizationParameter,
)
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    CONFIRMED_RULES,
    AccountParameter,
    ConfirmationIdParameter,
)

TOOLS = {
    "certificate_order": (
        "Order a certificate",
        "Order a one-year SSL certificate of a package for the names of a CSR file of the "
        "gandi-mcp work directory, with optional alternative names; the price is shown "
        "on the confirmation. Then follow its validation with certificate_details.",
    ),
    "certificate_renew": (
        "Renew a certificate",
        "Renew a renewable certificate for one year, optionally with a new CSR file; the "
        "price is shown on the confirmation.",
    ),
}


class CertificateOrderTools(ToolModule):
    """The certificate orders, registered only when ``orders_enabled`` (ADR 24)."""

    def __init__(
        self,
        orders: DomainOrderRunner,
        work_directory: WorkDirectory,
        *,
        orders_enabled: bool = False,
    ) -> None:
        """``orders`` must hide the certificate contacts and PEM texts (ADR 25)."""
        self._orders = orders
        self._work_directory = work_directory
        self._orders_enabled = orders_enabled

    def register(self, server: MCPServer) -> None:
        if not self._orders_enabled:
            return
        for name, function in (
            ("certificate_order", self.certificate_order),
            ("certificate_renew", self.certificate_renew),
        ):
            title, description = TOOLS[name]
            server.add_tool(
                function,
                name=name,
                title=title,
                description=description + CONFIRMED_RULES,
                annotations=BILLABLE,
            )

    async def certificate_order(
        self,
        package: PackageParameter,
        ctx: Context[Any, Any],
        *,
        csr_file: CsrFileParameter = None,
        names: NamesParameter = None,
        dcv_method: DcvMethodParameter = None,
        paying_organization: PayingOrganizationParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Order a certificate."""

        async def build() -> CertificateOrder:
            csr = await read_csr(self._work_directory, csr_file)
            if csr is None:
                raise InvalidCertificateInputError("a CSR file is required")
            return CertificateOrder(
                PackageName(package),
                csr,
                certificate_names(names or []),
                DcvMethod.parse(dcv_method) if dcv_method else None,
            )

        return await self._orders.order(ctx, build, account, confirmation_id, paying_organization)

    async def certificate_renew(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        csr_file: CsrFileParameter = None,
        dcv_method: DcvMethodParameter = None,
        paying_organization: PayingOrganizationParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Renew a certificate."""

        async def build() -> CertificateRenewal:
            return CertificateRenewal(
                CertificateId(certificate_id),
                await read_csr(self._work_directory, csr_file),
                DcvMethod.parse(dcv_method) if dcv_method else None,
            )

        return await self._orders.order(ctx, build, account, confirmation_id, paying_organization)
