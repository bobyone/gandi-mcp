<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 27. Verify and store a renewed Personal Access Token in the account service

- Status: accepted
- Date: 2026-11-29
- Issue: #27

## Context

Gandi can issue a token with the current token's scopes. Renewal returns the new
secret in some successful responses, while the documented 201 response can omit it.

## Decision

The tool obtains confirmation for the account and optional expiry. The account
service calls an injected token issuer, checks the Gandi sharing identifier with
both tokens, and stores the replacement under the existing keyring key. Renewal
is available on a read-only account.

A tool-level implementation was considered. Keeping renewal in the service places
keyring writes, identity validation and serialization in the same layer as the
existing token management.

## Consequences

An absent token or differing identity leaves the saved token in place. The
model receives the expiry. The previous Gandi token remains valid until it
expires or the user deletes it in the Gandi administration.
