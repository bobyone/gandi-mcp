# SPDX-FileCopyrightText: 2026 bobyone
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exceptions of the mail notion; their messages never hold an address."""


class MailError(Exception):
    """Base class of the mail errors."""


class InvalidMailInputError(MailError):
    """A mail value given to a tool is badly formed (a mail reference, for example)."""


class InvalidAddressError(InvalidMailInputError):
    """An email address is not valid."""


class MailDomainNotFoundError(MailError):
    """The domain has no mail hosted by Gandi, in either mail offer."""


class OfferOperationUnavailableError(MailError):
    """The mail offer of the domain does not provide this operation."""


class MailReferenceNotFoundError(MailError):
    """No mailbox or mail forward of the domain has this mail reference."""
