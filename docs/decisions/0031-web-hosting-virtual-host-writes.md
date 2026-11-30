<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-FileContributor: bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 31. Create and delete Web Hosting virtual hosts through the endpoint catalogue

## Status

Accepted for issue #34.

## Context

[ADR 30](0030-web-hosting-read-tools.md) added instance and virtual host reads.
The [Web Hosting API](https://api.gandi.net/docs/simplehosting/) accepts
virtual host creation asynchronously and confirms deletion with an empty
response. Creation can also request DNS changes or pass application settings.

## Decision

Use the shared catalogue and its write runner for the two operations.
Creation sends only a validated domain name and presents the HTTP 202
response as acceptance. Users check the result with the existing details
tool. Deletion requires server-side confirmation bound to the selected
account, instance identifier and domain name.

The shared write runner accepts an optional adapter that checks the
upstream status and projects the data before applying the existing filters.
The creation adapter reuses the virtual host view. The deletion adapter
requires HTTP 204 and discards the response data. Both endpoints suppress
upstream error details.

## Alternatives

- A dedicated operation workflow could isolate the response handling, at
  the cost of duplicating the single-endpoint path.
- Filtering after the runner returns would preserve its signature but lose
  the HTTP status and run shared filters on data the tool discards.

## Consequences

The two tools use the existing account and confirmation flows. DNS changes,
application settings and other Web Hosting operations require separate tools
or the Gandi administration interface. Verification uses simulated HTTP
responses because the public sandbox reference omits Web Hosting.
