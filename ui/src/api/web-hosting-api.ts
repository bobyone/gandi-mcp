// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-FileContributor: bobyone
// SPDX-License-Identifier: GPL-2.0-or-later

export interface WebHostingInstance {
  readonly id: string;
  readonly name: string | null;
  readonly status: string | null;
}

export interface VirtualHost {
  readonly fqdn: string;
  readonly status: string | null;
  readonly httpsStrategy: string | null;
}

export interface WebHostingPage<T> {
  readonly items: readonly T[];
  readonly page: number;
  readonly perPage: number;
  readonly total: number | null;
}

export class WebHostingError extends Error {}

export interface WebHostingApi {
  instances(account: string, page: number): Promise<WebHostingPage<WebHostingInstance>>;
  instance(account: string, instanceId: string): Promise<WebHostingInstance>;
  virtualHosts(
    account: string,
    instanceId: string,
    page: number,
  ): Promise<WebHostingPage<VirtualHost>>;
  virtualHost(account: string, instanceId: string, fqdn: string): Promise<VirtualHost>;
}
