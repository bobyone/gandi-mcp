# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-FileContributor: bobyone
# SPDX-License-Identifier: GPL-2.0-or-later

"""HTTPS strategies supported by the Gandi Web Hosting API."""

from enum import StrEnum


class HttpsStrategy(StrEnum):
    """The three HTTPS strategies accepted for a virtual host."""

    HTTP_ONLY = "HTTP_only"
    ALLOW_BOTH = "allow_HTTP_and_HTTPS"
    REDIRECT_TO_HTTPS = "redirect_HTTP_to_HTTPS"
