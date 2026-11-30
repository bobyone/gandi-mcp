---
name: gandi-mcp-manage-organizations
description: Read or manage Gandi organizations and reseller customers, or look up the Gandi user identity. Use for Gandi Organization API tasks.
---

# Manage organizations

Use `user_identity`, `list_organizations`, `organization_details`,
`organization_customers` and `organization_customer` to identify the target.
Create with `organization_create` or `organization_customer_create`. Update
with `organization_update` or `organization_customer_update`, passing only
the names of the contact fields to edit. Direct the user to the private page
to enter or edit their contact details. Keep customer email propagation at
`never` unless the user asks to update domain owner addresses.

When the client renders MCP Apps, the user can also manage organizations and
customers in the "Organizations" screen of the Gandi app (`open_gandi_app`),
where they read and type the contact details themselves.

Each write opens a private confirmation page. Resume only after the user has
answered, using the same arguments and the returned `confirmation_id`.
