// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it, vi } from "vitest";
import { McpWebHostingApi } from "../../../src/api/mcp/mcp-web-hosting-api";
import type { ToolCaller } from "../../../src/api/mcp/tool-caller";
import { WebHostingError } from "../../../src/api/web-hosting-api";

const ID = "0f7326c2-0264-11eb-b47b-00163e7504b8";
const HOST = {
  fqdn: "www.example.net",
  status: "running",
  https_strategy: "redirect_HTTP_to_HTTPS",
  settings: { internal: "private" },
};

function setup(data: unknown, total?: unknown) {
  const callServerTool = vi.fn<ToolCaller["callServerTool"]>().mockResolvedValue({
    structuredContent: { untrusted_data: data, total_count: total },
  });
  return { api: new McpWebHostingApi({ callServerTool }), callServerTool };
}

describe("McpWebHostingApi", () => {
  it("calls the instance read tools with an explicit account and projects display fields", async () => {
    const item = { id: ID, status: 1, name: "Production", connection_details: "private" };
    const { api, callServerTool } = setup([item], 27);
    const expected = { id: ID, name: "Production", status: null };
    expect(await api.instances("Other", 2)).toEqual({
      items: [expected],
      page: 2,
      perPage: 25,
      total: 27,
    });
    expect(callServerTool).toHaveBeenLastCalledWith({
      name: "web_hosting_instance_list",
      arguments: { account: "Other", page: 2, per_page: 25 },
    });
    callServerTool.mockResolvedValueOnce({ structuredContent: { untrusted_data: item } });
    expect(await api.instance("Other", ID)).toEqual(expected);
    expect(callServerTool).toHaveBeenLastCalledWith({
      name: "web_hosting_instance_details",
      arguments: { account: "Other", instance_id: ID },
    });
  });

  it("scopes both virtual host requests to the account and instance", async () => {
    const { api, callServerTool } = setup([HOST], -1);
    const expected = { fqdn: HOST.fqdn, status: HOST.status, httpsStrategy: HOST.https_strategy };
    expect(await api.virtualHosts("Other", ID, 1)).toEqual({
      items: [expected],
      page: 1,
      perPage: 25,
      total: null,
    });
    expect(callServerTool).toHaveBeenLastCalledWith({
      name: "web_hosting_virtual_host_list",
      arguments: { account: "Other", instance_id: ID, page: 1, per_page: 25 },
    });
    callServerTool.mockResolvedValueOnce({ structuredContent: { untrusted_data: HOST } });
    expect(await api.virtualHost("Other", ID, HOST.fqdn)).toEqual(expected);
    expect(callServerTool).toHaveBeenLastCalledWith({
      name: "web_hosting_virtual_host_details",
      arguments: { account: "Other", instance_id: ID, virtual_host: HOST.fqdn },
    });
  });

  it.each(
    [null, {}, Array<unknown>(26).fill({ id: ID }), [[]], [{ id: "invalid" }]].map((data) => ({
      data,
    })),
  )("rejects a malformed instance page", async ({ data }) => {
    await expect(setup(data).api.instances("Other", 1)).rejects.toBeInstanceOf(WebHostingError);
  });

  it("rejects malformed or mismatched details and hides tool errors", async () => {
    const { api, callServerTool } = setup({ id: "8a7326c2-0264-11eb-b47b-00163e7504b8" });
    await expect(api.instance("Other", ID)).rejects.toBeInstanceOf(WebHostingError);
    callServerTool.mockResolvedValueOnce({
      structuredContent: { untrusted_data: { fqdn: "other.example.net" } },
    });
    await expect(api.virtualHost("Other", ID, HOST.fqdn)).rejects.toBeInstanceOf(WebHostingError);
    callServerTool.mockResolvedValueOnce({
      structuredContent: { untrusted_data: { fqdn: "invalid domain" } },
    });
    await expect(api.virtualHost("Other", ID, HOST.fqdn)).rejects.toBeInstanceOf(WebHostingError);
    callServerTool.mockRejectedValueOnce(new Error("provider-private"));
    await expect(api.instances("Other", 1)).rejects.toThrow("Web Hosting read failed.");
  });
});
