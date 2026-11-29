<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 22. A confirmation that names an address is shown on the local page only

- Status: accepted
- Date: 2026-11-29
- Issue: #19
- Extends: [ADR 17](0017-private-inputs-with-confirmation.md), [ADR 20](0020-mail-addresses-hidden-from-the-model.md)

## Context

The model designates a mailbox or a mail forward by its mail reference (ADR 20).
Before deleting, purging or renewing it, the user must see which address is
concerned, or the confirmation is blind. The description of such a
confirmation therefore holds an address.

ADR 17 already keeps the private inputs on the local page: elicitation goes
through the MCP client, which may show the text to its model. A confirmation
without inputs, such as a deletion, could still be asked through elicitation,
with the address in its message.

## Decision

- `Operation.private_description` tells that `describe()` holds private data.
  `ConfirmationRequest.private_description` carries it. The
  `ConfirmationService` then only uses the channels that collect private inputs
  (the local page), as for a request with private inputs.
- Every mail write (`MailWrite`) declares it, except those whose description
  names no address (slot refund, mail settings, DNS validation). The mailbox
  renewal declares it too.
- The address in the description is read by `prepare`, before the
  confirmation; on resume, the operation reads it again before writing.

## Alternatives considered

- **No address in the description**: the user would confirm the deletion of a
  mailbox without knowing which one.
- **Hiding the address in the elicitation message**: the message would hold a
  reference that the user cannot read either.

## Consequences

- Without a browser, the confirmations of the mail writes cannot be given;
  the MCP App remains the normal path to manage mailboxes.
- The model only receives a pending confirmation and a mail reference.
