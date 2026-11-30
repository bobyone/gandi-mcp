<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 28. Minimize organization, customer and identity results

- Status: accepted
- Date: 2026-11-29
- Issue: #27
- Extends: [ADR 10](0010-model-visible-results.md)

## Context

Organization API responses can contain personal names, addresses, phone numbers
and identifiers for taxation. The model needs stable resource identifiers and a
limited set of attributes.

## Decision

Use a dedicated allowlist filter before the secret and long text filters. Show an
organization's legal name only for companies, associations and public bodies.
Show only the sharing identifier, user name and language for the user identity.
Discard free-text Gandi errors for these endpoints. Use the private local page
for a destructive operation's target name and confirmation.

Reusing the domain contact filter was considered. It removes identifiers and
names that the model needs to distinguish organizations and customers.

## Consequences

The MCP tools expose a minimized result. Full contact details are reserved for
private user interaction and the MCP App in later deliveries.
