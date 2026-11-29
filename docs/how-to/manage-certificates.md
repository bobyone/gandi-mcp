<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Manage your SSL certificates

Look up your Gandi SSL certificates and their packages, prepare the domain
control validation (DCV) of a certificate, download a certificate with its
intermediate certificate, and change, update, revoke, order or renew a
certificate. gandi-mcp uses the Gandi Certificate API. The Gandi sandbox has no
Certificate API: these tools work in production only.

## What the assistant never sees

- The **contacts** attached to a certificate (name, email, phone,
  organization) are never shown to the AI model: they appear as `hidden`
  (ADR 25).
- The **certificate** and **CSR** texts are withheld from the conversation:
  download the certificate to a file instead.
- Your **private key** is never read nor asked for. Keep it on your server.

## From the conversation

Ask your assistant, for example "which certificates expire this year", "what
does the certificate of www.example.com cover" or "which package allows a
wildcard". It uses the `certificate_*` tools (see the
`gandi-mcp-manage-certificates` skill):

- `certificate_list` lists the certificates, filtered by status (`pending`,
  `valid`, `revoked`, `replaced`, `replaced_rev`, `expired`), common name,
  covered name or package, sorted by end date by default;
- `certificate_details` shows one certificate: names, package, status, step
  (`step_nb`, from 0 "starting" to 5 "delivery"), dates, DCV method and whether
  it can be renewed or reissued;
- `certificate_packages` and `certificate_package` list the packages:
  provider, most names, wildcard, warranty. Gandi gives no price there;
- `certificate_tags` lists the tags of a certificate.

## Prepare the domain control validation

Gandi issues a certificate once you prove that you control its names: by email,
DNS record, file or HTTP(S). To see what to publish:

- for a planned certificate, `certificate_dcv_parameters` with its CSR file,
  and optionally other names, its package and the DCV method. Gandi refuses
  this route without a CSR;
- for an existing certificate, `certificate_dcv_details`, optionally with
  another method or a new CSR file.

Both change nothing at Gandi. With the `dns` method, the result gives the DNS
records to add: if the zone is on LiveDNS, ask the assistant to add them (see
[manage your DNS records](manage-dns-records.md)).

A CSR is read from a file of the work directory (`files.work_directory`, see
[export and import a zone](export-and-import-a-zone.md)): put the `.csr` file
there and give its path, for example `csr/example.com.csr`. The file holds one
PEM `CERTIFICATE REQUEST` block of at most 64 KiB.

## Download a certificate

`certificate_download` writes two files to the work directory:

- the certificate, by default `certificates/<common name>.crt`;
- its intermediate certificate, by default
  `certificates/<common name>.chain.pem`.

A wildcard certificate `*.example.com` gives
`certificates/_wildcard.example.com.crt`. Give `file` and `chain_file` for
other names. An existing file is replaced only when you ask for it
(`overwrite`), and both files are checked before either is written.

`certificate_intermediate_download` writes the intermediate certificate of a
certificate type (`cert_std` or `cert_pro`) and provider (`Sectigo` or
`Digicert`) to a file. It needs no certificate of your own.

These reads work on a read-only account.

## Change a certificate

These need a write account:

- `certificate_tags_add`, `certificate_tags_remove` and `certificate_tags_replace`
  change its tags;
- `certificate_dcv_method_set` changes the DCV method of a pending certificate,
  and `certificate_dcv_resend` sends the validation email again (email method
  only);
- `certificate_update` replaces a reissuable certificate with a new one: a new
  CSR file, other alternative names or another DCV method. Gandi checks it
  first, then you confirm it on a page that names the certificate;
- `certificate_revoke` revokes a valid certificate for good, after the same
  kind of confirmation.

## Order or renew a certificate

`certificate_order` (a package, a CSR file, optional alternative names and DCV
method) and `certificate_renew` order one year, at the price shown on the
confirmation page (ADR 7). They are listed only when the feature flag
`certificate_orders` of the `[features]` section of the configuration is
`true`: their price, read from the Gandi Billing catalogue, is not yet checked
against what Gandi charges (ADR 24). Otherwise, order and renew from the Gandi
administration.

An order checks first that the names of the CSR fit the package (number of
names, wildcard), and lists them on the confirmation page. Then follow the
validation with `certificate_details` and `certificate_dcv_details`.

## From the "Certificates" screen of the MCP App

When your client renders the MCP App, ask "open the Gandi app" and select the
**Certificates** tab. It is read-only:

1. Choose the **account** and, optionally, a **certificate status**.
2. The table shows each certificate: common name, package, status (with its
   step while it is pending), expiry date and DCV method.
3. **Details** shows its alternative names, dates, and whether it can be renewed
   or reissued. For a pending certificate, it also shows what to publish for its
   domain control validation.

To change, renew or order a certificate, ask the assistant.
