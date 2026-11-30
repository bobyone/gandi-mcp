# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""The families of products the Gandi price catalogue knows."""

from enum import StrEnum


class ProductType(StrEnum):
    """A product type of ``GET /billing/price/{type}``, as Gandi names it."""

    CLOUD = "cloud"
    DOMAIN = "domain"
    DOMAIN_OPTION = "domain_option"
    ISSUED_CERT = "issued-cert"
    MAILBOX = "mailboxv2"
    OPENSTACK = "openstack"
    PHONE_ADVISORY = "phone_advisory"
    SIMPLE_HOSTING = "simple-hosting"
    TMCH = "tmch"
