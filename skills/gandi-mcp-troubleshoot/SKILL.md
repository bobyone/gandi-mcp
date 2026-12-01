---
name: gandi-mcp-troubleshoot
description: Diagnose gandi-mcp problems (server not starting or not connected, configuration errors, missing tools, MCP App does not show, keyring unavailable, token refused or expired, token or confirmation page not opening or expired) and read its logs. Use when gandi-mcp fails, disconnects, or behaves unexpectedly.
---

<!-- SPDX-FileContributor: bobyone -->

# Troubleshoot gandi-mcp

If the MCP App does not show, use the
[host connection guide](../../docs/how-to/open-the-gandi-app.md) to check the
client surface and registration. In Claude Desktop Chat, use the local
server registration. In a compatible host, ask “Open the Gandi app”. If
the client only exposes tools in conversation, ask for the operation directly.
If tools are also missing, check the server connection as follows.

1. Check the version:
   `uvx --from git+https://github.com/bobyone/gandi-mcp gandi-mcp --version`.
   A failure here points to `uv` or the network; reinstall with the
   `gandi-mcp-install` skill.
2. Exit status 2 at start means a configuration error: the log line names the
   invalid key. Ask the user to compare their file with `gandi-mcp.example.toml`;
   never open their `gandi-mcp.toml` yourself.
3. Logs go to stderr, which the client captures:
   - Claude Code: `/mcp` shows the server status; `claude --debug` shows its
     output;
   - Claude Desktop: the MCP log files of the application (Settings,
     Developer);
   - Codex: the client's session logs.
   For more detail, ask the user to set `logging.level = "DEBUG"` in their
   configuration and restart the client.
4. Account and token problems (the tool message names the remedy):
   - "keyring of the system is unavailable": on Linux, start or install a
     Secret Service (GNOME Keyring, KWallet, KeePassXC) and unlock it; on
     macOS, unlock the login keychain. gandi-mcp never falls back to a file;
   - "Gandi refused the token": the token is invalid, revoked, expired, or
     belongs to the other environment (a sandbox token does not work in
     production). Replace it with `replace_account_token`;
   - "missing from the keyring": the keyring entry was deleted; replace the
     token;
   - "removal of this account was interrupted" (`removal_pending: true` in
     `list_accounts`): remove the account again with `remove_account` to
     finish it;
   - "preferences cannot be read or saved": the preferences file is unreadable
     or was written by a newer version. Ask the user to check it (path:
     `preferences.path`, by default `gandi-mcp/preferences.json` in the user
     configuration directory); never open it yourself.
5. Local pages (token entry, confirmation):
   - nothing opened: the client has no URL elicitation and no browser could be
     opened (for example over SSH). Use a client with the MCP App or
     elicitation, or run gandi-mcp on a computer with a browser;
   - "expired or already used": pages last 10 minutes (token) or 5 minutes
     (confirmation) by default and accept one answer; ask for a new one;
   - "request was refused": the page was opened from another address than
     `127.0.0.1`, or from another site.
6. DNS zones (LiveDNS) and files:
   - "did not find this resource" on a `livedns_*` tool: the domain is not
     served by LiveDNS for this account (check `livedns_domains` and
     `domain_livedns_status`), or the record does not exist;
   - "record name or type is not valid": the name must be relative to the
     zone (`@`, `www`, `_dmarc`), without the domain nor a trailing dot;
   - "conflicts with the current state": for example a CNAME next to other
     records of the same name;
   - "snapshot of the zone could not be taken": nothing was changed; retry, or
     uncheck the snapshot box if the user accepts the risk;
   - "too many records for one replacement": export the zone, edit the file,
     import it (`livedns_zone_import`);
   - "too large to be read": raise `files.max_zone_file_size`;
   - a value shown as `{"withheld": "long_text"}` (DKIM keys, long TXT) is
     withheld from the model on purpose: export the zone to read it;
   - "file path is not allowed": the path must be relative to the work
     directory, without `..` nor a drive letter; "already exists": choose
     another name or ask to replace it; "could not be read or written": check
     that the user can write the work directory (`files.work_directory`).
7. Mail:
   - "This domain has no Gandi mail": neither mail offer knows the domain;
     check its name (a domain of the legacy offer is not listed by
     `mail_domains`, name it);
   - "No mailbox or mail forward of this domain has this mail reference": list
     them again; references are specific to the account and change if the
     `mail-reference-key` keyring entry was deleted;
   - "not available with the mail offer of this domain": the operation exists
     on the other offer only;
   - "No free slot of this mailbox type": buy one (`mail_slot_purchase`,
     current offer, listed only with the `features.mail_orders` flag;
     otherwise at Gandi) or delete a mailbox of that type;
   - "already used in the domain by a mailbox or a mail forward": the address
     typed on the confirmation page is taken; ask again with another one;
   - "Gandi gives no price for the orders of the legacy mail offer": renew or
     buy from the Gandi administration;
   - "This slot cannot be refunded": only a free slot still within its refund
     delay is refunded (legacy offer);
   - a mail change cannot be confirmed without a browser: its confirmation page
     names the mailbox and is never shown in the conversation;
   - `[address hidden]` in a message is on purpose: addresses never reach the
     model.
8. Certificates:
   - "does not hold one PEM certificate signing request": the CSR file is not
     a `CERTIFICATE REQUEST` PEM block of at most 64 KiB (a private key or a
     certificate was given): put the `.csr` file in the work directory;
   - `hidden` contacts and withheld certificate texts are on purpose (ADR 25):
     download the certificate to a file;
   - a pending certificate shows its `step_nb`: 4 means that the domain control
     validation is waiting (see `certificate_dcv_details`);
   - "do not fit the certificate package": the CSR and the names need more
     names or a wildcard than the package covers: choose another package;
   - "does not offer to renew" or "to update": Gandi reports the certificate as
     not renewable or not reissuable now; "Only a valid certificate can be
     revoked": check its status;
   - `certificate_order` or `certificate_renew` missing: the
     `features.certificate_orders` flag is off (ADR 24);
   - "not found" on the sandbox: the Gandi sandbox has no Certificate API.
9. Logs contain no token nor personal data by design. Still check a log line
   before quoting it in an issue.
10. If the problem persists, use the `gandi-mcp-report-issue` skill.

If token renewal fails, check the account and environment and whether Gandi can
verify the current token. If Gandi returns no renewed token, the saved token
is kept. Use the account management skill to replace a token that has expired.
