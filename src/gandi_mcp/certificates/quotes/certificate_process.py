# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The processes of a certificate that Gandi charges."""

from enum import StrEnum


class CertificateProcess(StrEnum):
    """Ordering a new certificate, or renewing one (Billing ``processes``)."""

    CREATE = "create"
    RENEW = "renew"
