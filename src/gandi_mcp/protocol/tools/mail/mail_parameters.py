# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Parameters shared by the mail tools."""

from typing import Annotated, Literal

from pydantic import Field

MailDomainParameter = Annotated[
    str,
    Field(
        description="Domain whose mail is hosted by Gandi, e.g. example.com (Unicode accepted).",
        max_length=253,
    ),
]
MailboxReferenceParameter = Annotated[
    str,
    Field(
        description="Mail reference of the mailbox (mbx-...), as listed by mail_mailboxes.",
        max_length=40,
    ),
]
MailForwardReferenceParameter = Annotated[
    str,
    Field(
        description="Mail reference of the mail forward (fwd-...), as listed by mail_forwards.",
        max_length=40,
    ),
]
MailboxTypeParameter = Annotated[
    str,
    Field(
        description="Mailbox type as Gandi names it (standard, premium...; see mail_products "
        "or mail_slots).",
        min_length=1,
        max_length=64,
    ),
]
MonthsParameter = Annotated[
    Literal[1, 12],
    Field(description="Paid period in months: 1 or 12."),
]
