# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Organization types in the Gandi Organization API."""

from enum import StrEnum


class OrganizationType(StrEnum):
    """The type of an organization or a customer."""

    INDIVIDUAL = "individual"
    COMPANY = "company"
    ASSOCIATION = "association"
    PUBLIC_BODY = "publicbody"
