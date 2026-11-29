# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Value object of a change of a mailbox."""

from dataclasses import dataclass, field

from gandi_mcp.mail.changes.autorenew_change import AutorenewChange
from gandi_mcp.mail.changes.responder_change import ResponderChange
from gandi_mcp.secrets.secret_value import SecretValue


@dataclass(frozen=True)
class MailboxChange:
    """What changes in a mailbox; a part left ``None`` is kept as it is.

    Attributes:
        aliases: The full new list of the local parts of its aliases; personal data.
        responder: Its new responder.
        autorenew: Its new automatic renewal.
        password: Its new password, a secret.
    """

    aliases: tuple[str, ...] | None = field(default=None, repr=False)
    responder: ResponderChange | None = None
    autorenew: AutorenewChange | None = None
    password: SecretValue | None = field(default=None, repr=False)
