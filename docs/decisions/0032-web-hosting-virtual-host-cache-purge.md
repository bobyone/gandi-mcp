<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 32. Purge a Web Hosting virtual host cache through the endpoint catalogue

## Status

Accepted for issue #36.

## Context

[ADR 31](0031-web-hosting-virtual-host-writes.md) introduced virtual host
creation and deletion. The [Gandi Web Hosting API](https://api.gandi.net/docs/simplehosting/)
has a dedicated DELETE request for purging the cached responses of one
virtual host and confirms the purge with HTTP 204.

## Decision

Add a destructive endpoint and register it through the existing
`WebHostingTools` adapter. Use the same account selection, identifier
validation and result filtering as the other Web Hosting tools. Bind
the confirmation to the purge operation, account, instance identifier
and virtual host domain name. Check for HTTP 204 and discard response
data through the shared empty-response adapter. Suppress upstream errors.

## Alternatives

- A dedicated workflow would isolate cache logic at the cost of duplicating
  account selection, confirmation and error handling.
- A generic DELETE wrapper would broaden the tool's resource scope beyond
  the virtual host cache.

## Consequences

The purge works in pure MCP. It uses the existing confirmation channels
and transient account and target data. Integration tests use simulated
HTTP responses because the public sandbox reference omits Web Hosting.
