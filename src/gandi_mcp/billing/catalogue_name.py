# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a product name or a billing process of the price catalogue."""

import re
from dataclasses import dataclass

from gandi_mcp.billing.exceptions import InvalidBillingInputError

NAME = re.compile(r"(?=.{1,64}\Z)\.?[A-Za-z0-9][A-Za-z0-9._-]*")
MAX_NAMES = 50


@dataclass(frozen=True)
class CatalogueName:
    """A product name (``com``, ``cert_std_1_0_0``) or a billing process (``create``).

    Gandi documents neither list: any short name of letters, digits, ``.``, ``_`` or
    ``-`` is passed, and Gandi answers with what it knows.
    """

    value: str

    def __post_init__(self) -> None:
        cleaned = self.value.strip()
        if not NAME.fullmatch(cleaned):
            raise InvalidBillingInputError("not a product or process name")
        object.__setattr__(self, "value", cleaned)


def catalogue_names(texts: list[str]) -> list[str]:
    """Distinct names, in the given order; at least one, at most 50.

    Raises:
        InvalidBillingInputError: if one is invalid, or there are none or too many.
    """
    if not texts or len(texts) > MAX_NAMES:
        raise InvalidBillingInputError("give 1 to 50 names")
    names: list[str] = []
    for text in texts:
        name = CatalogueName(text).value
        if name not in names:
            names.append(name)
    return names
