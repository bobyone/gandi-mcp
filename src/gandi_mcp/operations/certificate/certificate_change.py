# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""A change of one certificate, allowed only by the state Gandi reports for it."""

from collections.abc import Callable, Mapping

from gandi_mcp.accounts.environment import Environment
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import CertificateName
from gandi_mcp.certificates.exceptions import (
    CertificateNotReplaceableError,
    CertificateNotRevocableError,
    DcvResendUnavailableError,
    InvalidCertificateInputError,
)
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.gandi.gandi_client import GandiClient
from gandi_mcp.gandi.gandi_response import GandiResponse, JsonValue
from gandi_mcp.i18n.localized_text import LocalizedText
from gandi_mcp.i18n.message import Message
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.confirmation_answer import ConfirmationAnswer
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.operation import Operation
from gandi_mcp.operations.operation_category import OperationCategory
from gandi_mcp.secrets.personal_access_token import PersonalAccessToken

type Details = Mapping[str, JsonValue]
type Requirement = Callable[[Details], None]


def replaceable(details: Details) -> None:
    """Raises: CertificateNotReplaceableError unless Gandi offers an update."""
    if details.get("reissuable") is not True:
        raise CertificateNotReplaceableError("Gandi does not offer to update this certificate")


def revocable(details: Details) -> None:
    """Raises: CertificateNotRevocableError unless the certificate is valid."""
    if details.get("status") != "valid":
        raise CertificateNotRevocableError("only a valid certificate can be revoked")


def email_validated(details: Details) -> None:
    """Raises: DcvResendUnavailableError unless the DCV method is email."""
    if details.get("dcv_method") != "email":
        raise DcvResendUnavailableError("the DCV method is not email")


def common_name(details: Details) -> str | None:
    """The common name Gandi gives, when it is a certificate name (untrusted data)."""
    value = details.get("cn")
    try:
        return CertificateName(value).value if isinstance(value, str) else None
    except InvalidCertificateInputError:
        return None


async def certificate_details(
    client: GandiClient,
    environment: Environment,
    token: PersonalAccessToken,
    certificate: CertificateId,
) -> Details:
    """The details Gandi gives of a certificate.

    Raises:
        GandiError: if Gandi refuses, cannot be reached or answers without details.
    """
    response = await EndpointOperation(
        endpoints.CERTIFICATE, {"certificate": certificate.value}
    ).execute(client, environment, token)
    if not isinstance(response.data, dict):
        raise GandiUnexpectedResponseError("Gandi returned no certificate details")
    return response.data


class CertificateChange(Operation):
    """Run one endpoint on a certificate, once its details allow it.

    ``requirement`` checks the details Gandi reports (renewable, reissuable, status,
    DCV method) and raises the exception of the notion when they do not allow the
    change. It runs in ``prepare`` (before a confirmation, which then names the
    certificate by its common name) and again in ``execute``, so that a resumed or
    unconfirmed change is checked too.
    """

    def __init__(
        self,
        endpoint: Endpoint,
        certificate: CertificateId,
        body: JsonValue = None,
        requirement: Requirement | None = None,
        sharing_id: str | None = None,
    ) -> None:
        self._certificate = certificate
        self._requirement = requirement
        self._common_name: str | None = None
        self._inner = EndpointOperation(
            endpoint,
            {"certificate": certificate.value},
            {"sharing_id": sharing_id} if endpoint.query else None,
            body,
        )

    @property
    def name(self) -> str:
        return self._inner.name

    @property
    def category(self) -> OperationCategory:
        return self._inner.category

    def parameters(self) -> Mapping[str, JsonValue]:
        return self._inner.parameters()

    def describe(self) -> LocalizedText:
        message = self._inner.endpoint.description or Message(self.name)
        return LocalizedText(message, {"name": self._common_name or self._certificate.value})

    async def prepare(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> None:
        details = await certificate_details(client, environment, token, self._certificate)
        self._common_name = common_name(details)
        if self._requirement is not None:
            self._requirement(details)

    async def check(
        self, client: GandiClient, environment: Environment, token: PersonalAccessToken
    ) -> GandiResponse | None:
        return await self._inner.check(client, environment, token)

    async def execute(
        self,
        client: GandiClient,
        environment: Environment,
        token: PersonalAccessToken,
        answer: ConfirmationAnswer | None = None,
    ) -> GandiResponse:
        if self._requirement is not None:
            details = await certificate_details(client, environment, token, self._certificate)
            self._requirement(details)
        return await self._inner.execute(client, environment, token, answer)
