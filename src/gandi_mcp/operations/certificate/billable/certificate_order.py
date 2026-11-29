# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Order a certificate (``POST /certificate/issued-certs``)."""

import hashlib
from collections.abc import Mapping

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.certificates.certificate_names import WILDCARD, CertificateName
from gandi_mcp.certificates.csr import Csr
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import TooManyNamesError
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
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.certificate.certificate_messages import ORDER
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.quotes.quote import Quote
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken


def _names(data: JsonValue) -> list[str]:
    """The names Gandi reads from the CSR and the alternative names (``fqdns``)."""
    found = data.get("fqdns") if isinstance(data, dict) else None
    if not isinstance(found, list):
        raise GandiUnexpectedResponseError("Gandi returned no name for the certificate")
    return [CertificateName(name).value for name in found if isinstance(name, str)]


class CertificateOrder(BillableOperation):
    """A one-year certificate of a package, for the names of a CSR (ADR 24, ADR 25).

    ``prepare`` reads the package and asks Gandi which names the CSR and the
    alternative names give (DCV parameters, a read): the names must fit the package
    (number, wildcard), and the confirmation lists them.
    """

    def __init__(
        self,
        package: PackageName,
        csr: Csr,
        alternative_names: tuple[CertificateName, ...] = (),
        dcv_method: DcvMethod | None = None,
    ) -> None:
        self._package = package
        self._csr = csr
        self._alternative_names = alternative_names
        self._dcv_method = dcv_method
        self._names: list[str] = []

    @property
    def name(self) -> str:
        return "certificate_order"

    @property
    def supports_dry_run(self) -> bool:
        return True

    @property
    def follow_up(self) -> str | None:
        return "certificate_details"

    @property
    def order_path(self) -> tuple[str, ...]:
        return endpoints.CERTIFICATES_PATH

    def parameters(self) -> Mapping[str, JsonValue]:
        return {
            "package": self._package.value,
            "csr_sha256": hashlib.sha256(self._csr.pem.encode("utf-8")).hexdigest(),
            "altnames": [name.value for name in self._alternative_names],
            "dcv_method": self._dcv_method.value if self._dcv_method else None,
        }

    def describe(self) -> LocalizedText:
        return LocalizedText(
            ORDER, {"package": self._package.value, "names": ", ".join(self._names)}
        )

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        """Raises: TooManyNamesError, GandiError."""
        package = await EndpointOperation(
            endpoints.PACKAGE, {"package": self._package.value}
        ).execute(client, environment, token)
        body: dict[str, JsonValue] = {"csr": self._csr.pem, "package": self._package.value}
        if self._alternative_names:
            body["altnames"] = [name.value for name in self._alternative_names]
        parameters = await EndpointOperation(endpoints.DCV_PARAMETERS, {}, body=body).execute(
            client, environment, token
        )
        self._names = _names(parameters.data)
        details = package.data if isinstance(package.data, dict) else {}
        most = details.get("max_domains")
        if isinstance(most, int) and len(self._names) > most:
            raise TooManyNamesError("the package covers fewer names")
        wildcard = any(name.startswith(WILDCARD) for name in self._names)
        if wildcard and details.get("wildcard") is not True:
            raise TooManyNamesError("the package covers no wildcard")

    def quote_request(self, paying_organization: OrganizationId | None) -> CertificateQuoteRequest:
        return CertificateQuoteRequest(
            self._package, CertificateProcess.CREATE, paying_organization
        )

    def order_body(self, quote: Quote) -> JsonValue:
        body: dict[str, JsonValue] = {
            "package": self._package.value,
            "csr": self._csr.pem,
            "duration": YEARS,
        }
        if self._alternative_names:
            body["altnames"] = [name.value for name in self._alternative_names]
        if self._dcv_method is not None:
            body["dcv_method"] = self._dcv_method.value
        return body
