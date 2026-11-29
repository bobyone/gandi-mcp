# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the certificate notion; their messages never hold a CSR nor a contact."""


class CertificateError(Exception):
    """Base class of the certificate errors."""


class InvalidCertificateInputError(CertificateError):
    """A value given for a certificate operation is out of its bounds or format."""


class InvalidCsrError(InvalidCertificateInputError):
    """A file does not hold one PEM certificate signing request, or is too large."""


class TooManyNamesError(InvalidCertificateInputError):
    """The names exceed what the certificate package covers (number or wildcard)."""


class CertificateNotRenewableError(CertificateError):
    """Gandi does not offer to renew this certificate now."""


class CertificateNotReplaceableError(CertificateError):
    """Gandi does not offer to update (reissue) this certificate now."""


class CertificateNotRevocableError(CertificateError):
    """Only a valid certificate can be revoked."""


class DcvResendUnavailableError(CertificateError):
    """The DCV email can be sent again only when the DCV method is email."""
