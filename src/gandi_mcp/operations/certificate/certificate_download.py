# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Write a certificate and its intermediate certificate to the work directory."""

import asyncio
import re
from dataclasses import dataclass

from gandi_mcp.accounts.account_name import AccountName
from gandi_mcp.certificates.certificate_id import CertificateId
from gandi_mcp.certificates.certificate_names import WILDCARD, CertificateName
from gandi_mcp.certificates.exceptions import InvalidCertificateInputError
from gandi_mcp.confirmation.confirmation_context import ConfirmationContext
from gandi_mcp.files.work_directory import WorkDirectory
from gandi_mcp.files.written_file import WrittenFile
from gandi_mcp.gandi.exceptions import GandiUnexpectedResponseError
from gandi_mcp.operations.certificate import certificate_endpoints as endpoints
from gandi_mcp.operations.endpoint.endpoint_operation import EndpointOperation
from gandi_mcp.operations.operation_executor import OperationExecutor
from gandi_mcp.operations.text_file_exporter import TextFileExporter
from gandi_mcp.operations.untrusted_result import UntrustedResult

DIRECTORY = "certificates"
CERTIFICATE_SUFFIX = ".crt"
CHAIN_SUFFIX = ".chain.pem"
WILDCARD_STEM = "_wildcard."
# The name Gandi gives an intermediate certificate file (``intermediate`` field):
# untrusted, it fills one path segment only.
INTERMEDIATE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


@dataclass(frozen=True)
class DownloadedCertificate:
    """The files written: the certificate, and its intermediate certificate if any."""

    certificate: WrittenFile
    chain: WrittenFile | None


def default_stem(common_name: object, certificate: CertificateId) -> str:
    """``certificates/<common name>``, ``*.`` written ``_wildcard.``; the identifier
    when Gandi gives no valid common name."""
    try:
        name = CertificateName(common_name) if isinstance(common_name, str) else None
    except InvalidCertificateInputError:
        name = None
    if name is None:
        return f"{DIRECTORY}/{certificate.value}"
    stem = WILDCARD_STEM + name.value[len(WILDCARD) :] if name.wildcard else name.value
    return f"{DIRECTORY}/{stem}"


def intermediate_name(value: object) -> str | None:
    """The intermediate file name given by Gandi, when it is a plain file name."""
    if isinstance(value, str) and INTERMEDIATE_NAME.match(value) and ".." not in value:
        return value
    return None


class CertificateDownloader:
    """Download a certificate in PEM and its intermediate certificate to files.

    1. Read the certificate details: its common name (default file names) and the
       name of its intermediate certificate.
    2. Check that both targets stay in the work directory and do not exist (unless
       overwriting is asked), before writing anything.
    3. Export the certificate text, then the intermediate certificate, through the
       text exporter. Only the written files are described to the caller.
    """

    def __init__(
        self,
        executor: OperationExecutor,
        work_directory: WorkDirectory,
        exporter: TextFileExporter,
    ) -> None:
        self._executor = executor
        self._work_directory = work_directory
        self._exporter = exporter

    async def download(
        self,
        certificate: CertificateId,
        account: AccountName | None,
        context: ConfirmationContext,
        *,
        file: str | None = None,
        chain_file: str | None = None,
        overwrite: bool = False,
    ) -> DownloadedCertificate:
        """Raises: WorkDirectoryError, GandiError, the errors of the executor."""
        if file is not None and file == chain_file:
            raise InvalidCertificateInputError("the certificate and its chain need two files")
        path = {"certificate": certificate.value}
        details = await self._executor.run(
            EndpointOperation(endpoints.CERTIFICATE, path), account, context
        )
        if not isinstance(details, UntrustedResult) or not isinstance(details.data, dict):
            raise GandiUnexpectedResponseError("Gandi returned no certificate details")
        stem = default_stem(details.data.get("cn"), certificate)
        target = file or stem + CERTIFICATE_SUFFIX
        intermediate = intermediate_name(details.data.get("intermediate"))
        chain_target = (chain_file or stem + CHAIN_SUFFIX) if intermediate else None
        if chain_target == target:
            raise InvalidCertificateInputError("the certificate and its chain need two files")
        for relative_path in (target, chain_target):
            if relative_path is not None:
                await asyncio.to_thread(
                    self._work_directory.check_target, relative_path, overwrite=overwrite
                )
        written, _ = await self._exporter.export(
            EndpointOperation(endpoints.CERTIFICATE_TEXT, path),
            account,
            context,
            target,
            overwrite=overwrite,
        )
        chain = None
        if intermediate is not None and chain_target is not None:
            chain, _ = await self._exporter.export(
                EndpointOperation(endpoints.INTERMEDIATE_FILE, {"filename": intermediate}),
                account,
                context,
                chain_target,
                overwrite=overwrite,
            )
        return DownloadedCertificate(written, chain)
