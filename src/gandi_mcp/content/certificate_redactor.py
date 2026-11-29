# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Keep the contacts and the PEM texts of certificate data away from the model."""

from gandi_mcp.content.disclosure import Disclosure
from gandi_mcp.content.result_filter import ResultFilter
from gandi_mcp.gandi.gandi_response import JsonValue

# Fields of a certificate that describe a person or an organization: the contact,
# the identity details (``ida``), the jurisdiction (``joi``), the owner, the reseller
# (``middleman``) and the trade name.
CONTACT_FIELDS = frozenset({"contact", "ida", "joi", "owner", "middleman", "assumed_name"})
# Long texts kept for files: the certificate and the CSR in PEM, and the token of the
# trust logo, which identifies the customer.
PEM_FIELDS = frozenset({"cert", "csr", "trustlogo_token"})
HIDDEN = "hidden"
WITHHELD = "withheld: use certificate_download for the certificate"


class CertificateRedactor(ResultFilter):
    """Hide the certificate contacts and replace the PEM texts, at any depth (ADR 25).

    The contacts are personal data that no path needs: they are always hidden, the
    disclosure options do not apply. A PEM text is public but long: it goes to a
    file of the work directory instead.
    """

    def filter(self, data: JsonValue, disclosure: Disclosure) -> JsonValue:
        """Return a filtered copy of ``data``; ``disclosure`` is ignored."""
        if isinstance(data, list):
            return [self.filter(item, disclosure) for item in data]
        if not isinstance(data, dict):
            return data
        filtered: dict[str, JsonValue] = {}
        for key, value in data.items():
            if key in CONTACT_FIELDS:
                filtered[key] = HIDDEN if value else value
            elif key in PEM_FIELDS:
                filtered[key] = WITHHELD if value else value
            else:
                filtered[key] = self.filter(value, disclosure)
        return filtered
