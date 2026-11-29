# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a certificate order to price."""

from dataclasses import dataclass

from gandi_mcp.accounts.organization_id import OrganizationId
from gandi_mcp.certificates.package_name import PackageName
from gandi_mcp.certificates.quotes.certificate_process import CertificateProcess
from gandi_mcp.quotes.quote_request import QuoteRequest

YEARS = 1
"""Gandi issues every certificate for one year (multi-year is out of scope)."""


@dataclass(frozen=True)
class CertificateQuoteRequest(QuoteRequest):
    """A package, a process, one year, and the organization that would pay."""

    package: PackageName
    process: CertificateProcess
    paying_organization: OrganizationId | None = None
    years: int = YEARS
