<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 33. Change a Web Hosting virtual host's HTTPS strategy through the endpoint catalogue

## Status

Accepted for issue #38.

## Context

The [Gandi Web Hosting API](https://api.gandi.net/docs/simplehosting/) uses
one PATCH endpoint for the HTTPS strategy, application settings and
authorization to alter the linked DNS zone. Changing the HTTPS strategy can
affect how visitors reach the virtual host.

## Decision

Expose the HTTPS strategy as a pure MCP tool. Use the existing endpoint
catalogue and inject the shared runner into `WebHostingTools`. Accept the
three provider values through `HttpsStrategy` and send only
`https_strategy`. Require a writable account and bind server confirmation
to the account, environment, operation, target and request body. Require
HTTP 200, project the response through the existing virtual host view, and
suppress upstream error details.

## Alternatives

- A broad virtual host update would offer more settings in one call and
  couple changes with different effects on application and DNS resources.
- A dedicated workflow would isolate the strategy change and duplicate
  account selection, confirmations and error handling.

## Consequences

Users can change the strategy through the existing confirmation channels.
No new configuration or dependency is required. Integration tests use
simulated HTTP responses because the public sandbox reference omits
Web Hosting.
