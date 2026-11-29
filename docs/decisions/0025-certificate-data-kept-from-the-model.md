<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# 25. Certificate contacts and PEM texts kept from the model; CSRs and certificates go through files

- Status: accepted
- Date: 2026-11-29
- Issue: #19
- Extends: [ADR 10](0010-model-visible-results.md), [ADR 15](0015-work-directory.md)

## Context

A certificate of the Gandi Certificate API carries:

- its contacts (`contact`, `ida`, `joi`, `owner`, `middleman`, `assumed_name`): personal data of the user or their organization;
- its certificate and its CSR as PEM texts (`cert`, `csr`), and the token of its trust logo.

No path of the assistant needs the contacts. The PEM texts are public but long, and useful on disk rather than in the conversation. An order, a DCV check or an update needs a CSR, which the model should neither type nor read back. A private key must never be handled.

## Decision

- The certificate tools run with their own result filters: `CertificateRedactor` first, then the secret and long text filters.
  - At any depth, it replaces the contacts with `hidden`.
  - It replaces the PEM texts and the trust logo token with a notice pointing to `certificate_download`.
  - No disclosure option lifts it.
- A CSR is given as a file of the work directory, read bounded (64 KiB) and checked to be one PEM signing request (`Csr`). Its subject is never logged nor returned. No tool takes a private key.
- `certificate_download` reads the details of the certificate, then writes the certificate and its intermediate certificate to files of the work directory.
  - The default names are `certificates/<common name>.crt` and `.chain.pem`, with `*.` written `_wildcard.`.
  - Both targets are checked before anything is written, and an existing file is replaced only on request.
  - The result gives the file names only.
- The downloads and the DCV parameter routes change nothing at Gandi: they are reads, allowed on a read-only account.

## Alternatives considered

- **A disclosure option for the contacts**, as for `domain_details`: no use case, against minimization.
- **The CSR as a tool argument**: the model would carry it, and its subject may name a person.
- **The certificate text in the result**: long, withheld by the long text filter anyway, and useless in the conversation.

## Consequences

- The model sees the names, statuses, dates, package and DCV parameters of the certificates only.
- The user places the CSR in the work directory before an order, a DCV check or an update.
- The App reads the same filtered results; the "Certificates" screen needs no app-only tool.
