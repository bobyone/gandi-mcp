// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import {
  CertificatesError,
  type Certificate,
  type CertificatePage,
  type DcvParameters,
} from "../certificate";
import type { CertificatesApi } from "../certificates-api";
import { callTool, type ToolCaller } from "./tool-caller";

type Wire = Record<string, unknown>;

function record(value: unknown): Wire | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Wire)
    : null;
}

function items(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function text(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function texts(value: unknown): string[] {
  return items(value).filter((item): item is string => typeof item === "string");
}

function count(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function flag(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function certificate(wire: Wire): Certificate | null {
  const id = text(wire.id);
  const commonName = text(wire.cn_unicode) ?? text(wire.cn);
  if (id === null || commonName === null) return null;
  const unicode = texts(wire.altnames_unicode);
  const dates = record(wire.dates) ?? {};
  return {
    id,
    commonName,
    alternativeNames: unicode.length > 0 ? unicode : texts(wire.altnames),
    packageName: text(record(wire.package)?.name),
    status: text(wire.status),
    step: count(wire.step_nb),
    dcvMethod: text(wire.dcv_method),
    startsAt: text(dates.started_at),
    endsAt: text(dates.ends_at),
    renewable: flag(wire.renewable),
    reissuable: flag(wire.reissuable),
  };
}

/** One thing to publish, as text: Gandi gives strings or small objects. */
function shown(value: unknown): string | null {
  if (typeof value === "string") return value;
  const wire = record(value);
  if (wire === null) return null;
  const parts = Object.values(wire).filter(
    (part): part is string | number => typeof part === "string" || typeof part === "number",
  );
  return parts.length > 0 ? parts.join(" ") : null;
}

/**
 * Calls the certificate read tools of the model: they never return a contact nor a
 * PEM text (ADR 25), so the App needs no app-only tool (ADR 12).
 */
export class McpCertificatesApi implements CertificatesApi {
  constructor(private readonly caller: ToolCaller) {}

  async certificates(
    account: string,
    page: number,
    perPage: number,
    status?: string,
  ): Promise<CertificatePage> {
    const result = await this.call("certificate_list", {
      account,
      page,
      per_page: perPage,
      ...(status !== undefined && status !== "" && { status }),
    });
    return {
      certificates: items(result.untrusted_data).flatMap((item) => {
        const wire = record(item);
        const found = wire !== null ? certificate(wire) : null;
        return found !== null ? [found] : [];
      }),
      page: count(result.page) ?? page,
      perPage: count(result.per_page) ?? perPage,
      total: count(result.total_count),
    };
  }

  async certificate(account: string, id: string): Promise<Certificate> {
    const result = await this.call("certificate_details", { account, certificate_id: id });
    const wire = record(result.untrusted_data);
    const found = wire !== null ? certificate(wire) : null;
    if (found === null) throw new CertificatesError("");
    return found;
  }

  async dcvParameters(account: string, id: string): Promise<DcvParameters> {
    const result = await this.call("certificate_dcv_details", { account, certificate_id: id });
    const wire = record(result.untrusted_data) ?? {};
    return {
      method: text(wire.dcv_method),
      names: texts(wire.fqdns),
      records: items(wire.dns_records).flatMap((item) => {
        const line = shown(item);
        return line !== null ? [line] : [];
      }),
    };
  }

  private call(name: string, args: Wire): Promise<Wire> {
    return callTool(this.caller, name, args, (message) => new CertificatesError(message));
  }
}
