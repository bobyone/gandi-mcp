<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 17. Private inputs typed with a confirmation

- Status: accepted
- Date: 2026-11-29
- Issue: #19

## Context

The mail operations (issue #19) need values that are not secrets but must never
reach the model: the address of a new mailbox, its aliases, the destinations of
a mail forward, the message of a responder. They are personal data of the
mailbox users and of their correspondents, and the maintainer decided that the
model never receives them. In pure MCP, without the App, the user must still be
able to type them.

ADR 11 lets a confirmation ask for one secret, typed on the local page; ADR 14
adds a yes or no option. Neither carries ordinary text, nor several values, nor
a check of what was typed before the confirmation is accepted.

## Decision

- `ConfirmationInput` (`confirmation/confirmation_input.py`) is the abstraction
  of a value typed with a confirmation: a translatable `label`, a `max_length`
  and `is_secret`. `SecretInput` (ADR 11) is one of them. `PrivateInput`
  (`confirmation/private/`) is the other branch: a `key`, `required`, and
  `multiline`, with three implementations: `PrivateTextInput` (one line),
  `PrivateListInput` (one item per line) and `PrivateLongTextInput` (a text).
- `Operation.secret_input()` becomes `Operation.inputs()`, a tuple of inputs:
  one secret at most, private inputs with distinct keys, eight values at most.
  An operation asking for any is always confirmed and refused on a read-only
  account, as in ADR 11. `Operation.validate_inputs(secret, private_values)`
  returns the problems to show, none by default.
- A typed private value is a `PrivateValue`: masked in `repr` and `str`, never
  serializable, blank values and control characters refused (line ends allowed
  in multiline values, normalized to `\n`).
- `ConfirmationRequest` carries the inputs and a `validator`; the decision,
  the pending confirmation and `ConfirmationAnswer` carry `private_values` by
  key, an optional input left empty being absent.
- Only channels that `collects_private_inputs` serve such a request: the local
  page. Elicitation does not, because nothing guarantees that an MCP client
  keeps the answer of an elicitation from the model.
- The local page shows a text field or a text area per private input, required
  ones marked as such. An acceptance with a missing, invalid or refused value
  (validator) shows the page again (422) with the problems, translated, and
  with every field empty: nothing typed is written back into the page. A
  refusal needs no value.
- The executors check the typed values once more before running the operation
  (`typed_answer`): `SecretInputMissingError`, `PrivateInputMissingError`,
  `InvalidPrivateInputError`.
- Nothing typed goes back to the model: when anything was typed, Gandi error
  details are dropped, and the keys and texts of the result that contain a
  typed text are hidden. A secret is hidden inside any text, whatever its
  length (ADR 11); a private text shorter than four characters only hides an
  equal text, since it would hide too much otherwise. A confirmation holding typed values is dropped at its
  deadline, as a secret is.
- The local page accepts larger bodies (256 KiB) and more fields, for a long
  responder message.

## Alternatives considered

- **Private inputs through elicitation as well**: more convenient in clients
  that support forms, but the answer may be shown to the model, and the MCP
  specification discourages asking for sensitive data that way.
- **Model tool parameters**: the values would go through the model, which the
  maintainer refused.
- **Several secrets instead of private inputs**: a secret is masked while typed,
  which is wrong for an address or a message, and is never shown back to the
  user, not even on the confirmation.
- **Writing the values back into the page after an error**: friendlier, but a
  page kept open, cached or shared would then hold the values.

## Consequences

- Any operation can ask for private values; the mail operations are the first.
- The App does not need this: it sends such values as arguments of app-only
  tools, whose calls never reach the model (ADR 12).
- `Operation.secret_input()` is gone (internal API); `BillableOperation.order`
  receives the whole `ConfirmationAnswer` instead of the secret.
