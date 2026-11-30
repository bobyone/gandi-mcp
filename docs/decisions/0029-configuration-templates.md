<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 29. Keep configuration template settings private

## Context

Gandi configuration templates contain DNS record values, nameservers, web
redirections and mailbox logins. Gandi applies a template asynchronously. A
dispatch can report distinct outcomes for its tasks, and its raw response
includes a copy of the configuration.

## Decision

The Template endpoints use the common endpoint catalogue and operation
executor. Model reads return bounded template metadata and dispatch
states. The MCP App reads and edits the full configuration. Users of MCP
without the App enter settings in a private local confirmation form.
Gandi error details are suppressed for these requests.

An update supplies the complete payload when changing settings. A metadata
update may omit that payload. The operation checks that the template is
editable before updating or deleting it. Applying a template requires
confirmation for the template and domain on the selected account. The
server resolves the domain ID using that account, then sends it to Gandi.
The server extracts a dispatch UUID from Gandi's response and uses the fixed
dispatch route. It returns task states without the payload or provider
messages. The App polls that read while the dispatch is active. MCP clients
can resume tracking with the dispatch identifier.

## Alternatives

Passing the raw payload to model tools would offer a richer read but
disclose mailbox logins and other private values. Waiting inside the
apply call would simplify the tool interface but could exceed the
client's timeout while Gandi continues applying the template. Reapplying
after an ambiguous result could submit a second dispatch.

## Consequences

The confirmation authorizes the named domain and template identifier.
Gandi applies the settings stored when it accepts the request. Gandi's
apply endpoint accepts an identifier and exposes no version precondition.
The sandbox does not publish the Template API, so automated integration
tests exercise the documented response contract with fixtures.

[Gandi Template API](https://api.gandi.net/docs/template/) ·
[Gandi sandbox reference](https://api.sandbox.gandi.net/docs/)
