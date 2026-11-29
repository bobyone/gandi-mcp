# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Descriptions of the confirmed certificate operations, shown in their confirmation."""

from gandi_mcp.i18n.message import N_

UPDATE = N_("update the certificate {name}: Gandi replaces it with a new one")
REVOKE = N_("revoke the certificate {name} for good")
ORDER = N_("order a {package} certificate for {names}, for one year: {price} including taxes")
RENEW = N_("renew the certificate {name} for one year: {price} including taxes")
