<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 26. Prefill private inputs with current details

- Status: accepted
- Date: 2026-11-29
- Issue: #27
- Extends: [ADR 17](0017-private-inputs-with-confirmation.md)

## Context

Organization and customer updates let the user edit selected details. The tool
can name the fields, but the Gandi response and the new values can contain
personal data. ADR 17 establishes the local page as the private input channel.

## Decision

Read the selected fields from Gandi before opening the first confirmation.
Carry each bounded, valid initial text as a masked `PrivateValue` on its
`PrivateInput`. Only the local page renders it, with HTML escaping and
`Cache-Control: no-store`. The confirmation is bound to the account, target,
field selection and requested settings. On submission the page omits unchanged
optional fields and never reflects submitted values in the response. The
registry drops the initial values and the form validator after the answer or
at expiry. Resuming consumes the confirmation once without rereading the
prefill.

## Alternatives

Blank fields would keep the page private, but users would have to reconstruct
the current details from Gandi. Returning the details through the MCP tool would
make the current values available to the model, against ADR 28.

## Consequences

Edits of private details add one Gandi read before confirmation. Selected fields
that were left unchanged are omitted from the update. Only the local process
holds the initial values before confirmation.
