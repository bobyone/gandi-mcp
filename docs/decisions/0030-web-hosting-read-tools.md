<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 30. Read Web Hosting resources through the endpoint catalogue

## Status

Accepted for issue #32.

## Context

The fourth batch of [ADR 1](0001-project-framing.md) includes Gandi Web
Hosting. The Web Hosting API serves both resource metadata and private
information such as connection details and application settings. Its public
sandbox reference does not list this API.

## Decision

Declare the four instance and virtual host reads in the endpoint catalogue
([ADR 13](0013-shared-endpoint-catalogue.md)). Register them as
read-only MCP tools. The shared executor selects the account and uses its
Personal Access Token for each request. A virtual host is addressed by its
instance identifier and domain name.

Project successful responses onto allowlisted scalar fields before applying
the existing filters and untrusted-data framing. Always suppress upstream
error details for the Web Hosting routes. Validate instance identifiers as
UUIDs and virtual-host domain names with the existing IDNA value. Validate
that each result carries its mandatory identifier.

## Alternatives

- A dedicated HTTP client could wrap specialized workflows, at the cost of
  duplicating account selection, transport and error handling.
- Returning complete responses after dropping known sensitive fields would
  expose new upstream fields by default.
- A dedicated MCP App screen could display more details to the user. That
  requires a separate private disclosure contract and is a later delivery.

## Consequences

The tools work with read-only accounts and expose no write operations. Tests
exercise the documented requests over a simulated transport. Availability
against a real account remains unverified. GandiCloud VPS uses different
authentication and remains a separate integration.
