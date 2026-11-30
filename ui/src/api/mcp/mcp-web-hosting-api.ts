// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import {
  type VirtualHost,
  type WebHostingApi,
  WebHostingError,
  type WebHostingInstance,
  type WebHostingPage,
} from "../web-hosting-api";
import { callTool, type ToolCaller } from "./tool-caller";

const PAGE_SIZE = 25;
const UUID = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/u;
const DOMAIN = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/u;

function resource(value: unknown): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new WebHostingError("Expected a Web Hosting resource.");
  }
  return value as Record<string, unknown>;
}

function optionalText(value: unknown): string | null {
  return typeof value === "string" && value.length > 0 && value.length <= 280 ? value : null;
}

function instanceView(value: unknown): WebHostingInstance {
  const { id, name, status } = resource(value);
  if (typeof id !== "string" || id.length !== 36 || !UUID.test(id)) {
    throw new WebHostingError("Invalid Web Hosting instance identifier.");
  }
  return { id, name: optionalText(name), status: optionalText(status) };
}

function virtualHostView(value: unknown): VirtualHost {
  const { fqdn, status, https_strategy } = resource(value);
  if (typeof fqdn !== "string" || fqdn.length > 253 || !DOMAIN.test(fqdn)) {
    throw new WebHostingError("Invalid virtual host domain name.");
  }
  return { fqdn, status: optionalText(status), httpsStrategy: optionalText(https_strategy) };
}

export class McpWebHostingApi implements WebHostingApi {
  constructor(private readonly caller: ToolCaller) {}

  instances(account: string, page: number) {
    return this.collection("web_hosting_instance_list", { account }, page, instanceView);
  }

  async instance(account: string, instanceId: string): Promise<WebHostingInstance> {
    const data = await this.call("web_hosting_instance_details", {
      account,
      instance_id: instanceId,
    });
    const instance = instanceView(data.untrusted_data);
    if (instance.id !== instanceId) throw new WebHostingError("Unexpected Web Hosting instance.");
    return instance;
  }

  virtualHosts(account: string, instanceId: string, page: number) {
    return this.collection(
      "web_hosting_virtual_host_list",
      { account, instance_id: instanceId },
      page,
      virtualHostView,
    );
  }

  async virtualHost(account: string, instanceId: string, fqdn: string): Promise<VirtualHost> {
    const data = await this.call("web_hosting_virtual_host_details", {
      account,
      instance_id: instanceId,
      virtual_host: fqdn,
    });
    const host = virtualHostView(data.untrusted_data);
    if (host.fqdn !== fqdn) throw new WebHostingError("Unexpected virtual host.");
    return host;
  }

  private async collection<T>(
    tool: string,
    args: Record<string, unknown>,
    page: number,
    view: (value: unknown) => T,
  ): Promise<WebHostingPage<T>> {
    const result = await this.call(tool, { ...args, page, per_page: PAGE_SIZE });
    if (!Array.isArray(result.untrusted_data) || result.untrusted_data.length > PAGE_SIZE) {
      throw new WebHostingError("Expected a page of Web Hosting resources.");
    }
    const count = result.total_count;
    return {
      items: result.untrusted_data.map(view),
      page,
      perPage: PAGE_SIZE,
      total: typeof count === "number" && Number.isSafeInteger(count) && count >= 0 ? count : null,
    };
  }

  private call(tool: string, args: Record<string, unknown>) {
    return callTool(this.caller, tool, args, () => new WebHostingError("Web Hosting read failed."));
  }
}
