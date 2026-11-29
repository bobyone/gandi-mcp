# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Renew a certificate (``POST /certificate/issued-certs/{id}``)."""

import hashlib
from collections.abc import Mapping

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.csr import Csr
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import CertificateNotRenewableError
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.certificates.quotes.certificate_process import CertificateProcess
from gandi_mcp.certificates.quotes.certificate_quote_request import (
    YEARS,
    CertificateQuoteRequest,
)
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.operations.billable_operation import BillableOperation
from gandi_mcp.operations.certificate.certificate_change import certificate_details, common_name
from gandi_mcp.operations.certificate.certificate_endpoints import CERTIFICATES_PATH
from gandi_mcp.operations.certificate.certificate_messages import RENEW
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


class CertificateRenewal(BillableOperation):
    """Renew a renewable certificate for one year, priced as its package (ADR 24).

    ``prepare`` reads the certificate: it must be renewable, and its package names
    the product to price.
    """

    def __init__(
        self,
        certificate: CertificateId,
        csr: Csr | None = None,
        dcv_method: DcvMethod | None = None,
    ) -> None:
        self._certificate = certificate
        self._csr = csr
        self._dcv_method = dcv_method
        self._package: PackageName | None = None
        self._common_name: str | None = None

    @property
    def name(self) -> str:
        return "certificate_renew"

    @property
    def supports_dry_run(self) -> bool:
        return True

    @property
    def follow_up(self) -> str | None:
        return "certificate_details"

    @property
    def order_path(self) -> tuple[str, ...]:
        return (*CERTIFICATES_PATH, self._certificate.value)

    def parameters(self) -> Mapping[str, JsonValue]:
        csr = hashlib.sha256(self._csr.pem.encode("utf-8")).hexdigest() if self._csr else None
        return {
            "certificate": self._certificate.value,
            "csr_sha256": csr,
            "dcv_method": self._dcv_method.value if self._dcv_method else None,
        }

    def describe(self) -> LocalizedText:
        return LocalizedText(RENEW, {"name": self._common_name or self._certificate.value})

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        """Raises: CertificateNotRenewableError, GandiError."""
        details = await certificate_details(client, environment, token, self._certificate)
        if details.get("renewable") is not True:
            raise CertificateNotRenewableError("Gandi does not offer to renew this certificate")
        package = details.get("package")
        name = package.get("name") if isinstance(package, dict) else None
        if not isinstance(name, str):
            raise GandiUnexpectedResponseError("Gandi returned no package for the certificate")
        self._package = PackageName(name)
        self._common_name = common_name(details)

    def quote_request(self, paying_organization: OrganizationId | None) -> CertificateQuoteRequest:
        if self._package is None:  # pragma: no cover - prepare always runs first
            raise TypeError("a renewal is priced once prepared")
        return CertificateQuoteRequest(self._package, CertificateProcess.RENEW, paying_organization)

    def order_body(self, quote: Quote) -> JsonValue:
        body: dict[str, JsonValue] = {"duration": YEARS}
        if self._csr is not None:
            body["csr"] = self._csr.pem
        if self._dcv_method is not None:
            body["dcv_method"] = self._dcv_method.value
        return body
