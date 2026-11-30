# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Languages Gandi accepts for organization correspondence."""

from enum import StrEnum


class Language(StrEnum):
    ENGLISH = "en"
    SPANISH = "es"
    FRENCH = "fr"
    JAPANESE = "ja"
    SIMPLIFIED_CHINESE = "zh-hans"
    TRADITIONAL_CHINESE = "zh-hant"
