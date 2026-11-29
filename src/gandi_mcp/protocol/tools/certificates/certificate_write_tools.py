# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Model tools changing the Gandi certificates: tags, DCV, update and revocation."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import Field

from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import certificate_names
from gandi_mcp.certificates.certificate_tag import certificate_tags
from gandi_mcp.certificates.dcv_method import DcvMethod
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError
from gandi_mcp.files.work_directory import WorkDirectory
from gandi_mcp.gandi.gandi_response import JsonValue
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.certificate.certificate_change import (
    CertificateChange,
    email_validated,
    replaceable,
    revocable,
)
from gandi_mcp.operations.endpoint.endpoint import Endpoint
from gandi_mcp.operations.operation import Operation
from gandi_mcp.protocol.tool_module import ToolModule
from gandi_mcp.protocol.tools.certificates.certificate_parameters import (
    NO_CONTACT,
    CertificateIdParameter,
    CsrFileParameter,
    DcvMethodParameter,
    NamesParameter,
    read_csr,
)
from gandi_mcp.protocol.tools.endpoint_tool_runner import (
    CONFIRMED_RULES,
    DESTRUCTIVE,
    WRITE,
    AccountParameter,
    ConfirmationIdParameter,
    EndpointToolRunner,
)
from gandi_mcp.protocol.tools.livedns.livedns_parameters import SharingIdParameter, sharing_id

TagsParameter = Annotated[
    list[Annotated[str, Field(max_length=100)]],
    Field(description="Tags, 1 to 100 characters each.", max_length=100),
]
RequiredMethodParameter = Annotated[
    DcvMethodParameter, Field(description="New domain control validation method.")
]
TOOLS: dict[str, tuple[str, str, Endpoint]] = {
    "certificate_tags_add": (
        "Add tags to a certificate",
        "Add tags to a certificate.",
        endpoints.TAGS_UPDATE,
    ),
    "certificate_tags_remove": (
        "Remove tags from a certificate",
        "Remove tags from a certificate.",
        endpoints.TAGS_UPDATE,
    ),
    "certificate_tags_replace": (
        "Replace the tags of a certificate",
        "Replace all the tags of a certificate (an empty list removes them all).",
        endpoints.TAGS_REPLACE,
    ),
    "certificate_dcv_method_set": (
        "Change the validation method of a certificate",
        "Change the domain control validation method of a pending certificate; read what "
        "to publish with certificate_dcv_details afterwards.",
        endpoints.DCV_METHOD,
    ),
    "certificate_dcv_resend": (
        "Send the validation email again",
        "Ask Gandi to send the domain control validation email again (email method only).",
        endpoints.DCV_RESEND,
    ),
    "certificate_update": (
        "Update a certificate",
        "Replace a reissuable certificate with a new one: a new CSR file, other "
        "alternative names or another DCV method. Gandi checks it first (dry run).",
        endpoints.UPDATE,
    ),
    "certificate_revoke": (
        "Revoke a certificate",
        "Revoke a valid certificate for good: servers using it are no longer trusted.",
        endpoints.REVOKE,
    ),
}


class CertificateWriteTools(ToolModule):
    """The changes of a certificate, each checked against its details first."""

    def __init__(self, runner: EndpointToolRunner, work_directory: WorkDirectory) -> None:
        """``runner`` must hide the certificate contacts and PEM texts (ADR 25)."""
        self._runner = runner
        self._work_directory = work_directory

    def register(self, server: MCPServer) -> None:
        for name, function in (
            ("certificate_tags_add", self.certificate_tags_add),
            ("certificate_tags_remove", self.certificate_tags_remove),
            ("certificate_tags_replace", self.certificate_tags_replace),
            ("certificate_dcv_method_set", self.certificate_dcv_method_set),
            ("certificate_dcv_resend", self.certificate_dcv_resend),
            ("certificate_update", self.certificate_update),
            ("certificate_revoke", self.certificate_revoke),
        ):
            title, description, endpoint = TOOLS[name]
            server.add_tool(
                function,
                name=name,
                title=title,
                description=description
                + (CONFIRMED_RULES if endpoint.confirmed else "")
                + NO_CONTACT,
                annotations=DESTRUCTIVE if endpoint.confirmed else WRITE,
            )

    async def _change(
        self,
        ctx: Context[Any, Any],
        account: str | None,
        confirmation_id: str | None,
        build: Callable[[], Awaitable[Operation]],
    ) -> dict[str, Any]:
        return await self._runner.write_operation(ctx, build, account, confirmation_id)

    async def certificate_tags_add(
        self,
        certificate_id: CertificateIdParameter,
        tags: TagsParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Add tags to a certificate."""

        async def build() -> CertificateChange:
            body: JsonValue = {"add": list[JsonValue](certificate_tags(tags)), "remove": []}
            return CertificateChange(endpoints.TAGS_UPDATE, CertificateId(certificate_id), body)

        return await self._change(ctx, account, None, build)

    async def certificate_tags_remove(
        self,
        certificate_id: CertificateIdParameter,
        tags: TagsParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Remove tags from a certificate."""

        async def build() -> CertificateChange:
            body: JsonValue = {"add": [], "remove": list[JsonValue](certificate_tags(tags))}
            return CertificateChange(endpoints.TAGS_UPDATE, CertificateId(certificate_id), body)

        return await self._change(ctx, account, None, build)

    async def certificate_tags_replace(
        self,
        certificate_id: CertificateIdParameter,
        tags: TagsParameter,
        ctx: Context[Any, Any],
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Replace the tags of a certificate."""

        async def build() -> CertificateChange:
            body: JsonValue = {"tags": list[JsonValue](certificate_tags(tags))}
            return CertificateChange(endpoints.TAGS_REPLACE, CertificateId(certificate_id), body)

        return await self._change(ctx, account, None, build)

    async def certificate_dcv_method_set(
        self,
        certificate_id: CertificateIdParameter,
        dcv_method: RequiredMethodParameter,
        ctx: Context[Any, Any],
        *,
        organization_id: SharingIdParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Change the DCV method of a certificate."""

        async def build() -> CertificateChange:
            if dcv_method is None:
                raise InvalidCertificateInputError("give the DCV method")
            return CertificateChange(
                endpoints.DCV_METHOD,
                CertificateId(certificate_id),
                {"method": DcvMethod.parse(dcv_method).value},
                sharing_id=sharing_id(organization_id),
            )

        return await self._change(ctx, account, None, build)

    async def certificate_dcv_resend(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        organization_id: SharingIdParameter = None,
        account: AccountParameter = None,
    ) -> dict[str, Any]:
        """Send the DCV email again."""

        async def build() -> CertificateChange:
            return CertificateChange(
                endpoints.DCV_RESEND,
                CertificateId(certificate_id),
                requirement=email_validated,
                sharing_id=sharing_id(organization_id),
            )

        return await self._change(ctx, account, None, build)

    async def certificate_update(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        csr_file: CsrFileParameter = None,
        names: NamesParameter = None,
        dcv_method: DcvMethodParameter = None,
        organization_id: SharingIdParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Update a certificate."""

        async def build() -> CertificateChange:
            body: dict[str, JsonValue] = {}
            csr = await read_csr(self._work_directory, csr_file)
            if csr is not None:
                body["csr"] = csr.pem
            if names:
                body["altnames"] = [name.value for name in certificate_names(names)]
            if dcv_method:
                body["dcv_method"] = DcvMethod.parse(dcv_method).value
            if not body:
                raise InvalidCertificateInputError("give a CSR file, names or a DCV method")
            return CertificateChange(
                endpoints.UPDATE,
                CertificateId(certificate_id),
                body,
                requirement=replaceable,
                sharing_id=sharing_id(organization_id),
            )

        return await self._change(ctx, account, confirmation_id, build)

    async def certificate_revoke(
        self,
        certificate_id: CertificateIdParameter,
        ctx: Context[Any, Any],
        *,
        organization_id: SharingIdParameter = None,
        account: AccountParameter = None,
        confirmation_id: ConfirmationIdParameter = None,
    ) -> dict[str, Any]:
        """Revoke a certificate."""

        async def build() -> CertificateChange:
            return CertificateChange(
                endpoints.REVOKE,
                CertificateId(certificate_id),
                requirement=revocable,
                sharing_id=sharing_id(organization_id),
            )

        return await self._change(ctx, account, confirmation_id, build)
