---
name: gandi-mcp-read-billing
description: Read Gandi account balances, prepaid accounts and price catalogues. Use when a user asks about Gandi balances or published prices.
---

# Read billing

Use `billing_summary` for the account or a specific organization. Use `billing_prices` with the product type, product names and processes. Read the currency and unit of duration before interpreting a price band. When the client renders MCP Apps, the "Billing" action of an account in the Gandi app (`open_gandi_app`) shows the same summary.
