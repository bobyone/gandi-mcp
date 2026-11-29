# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Parameters shared by the mail tools."""

from typing import Annotated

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
