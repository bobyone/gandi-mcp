// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it, vi } from "vitest";
import { CertificatesError } from "../../../src/api/certificate";
import { McpCertificatesApi } from "../../../src/api/mcp/mcp-certificates-api";
import type { ToolCaller } from "../../../src/api/mcp/tool-caller";

type Result = Awaited<ReturnType<ToolCaller["callServerTool"]>>;

function caller(...results: Result[]) {
  const fake = vi.fn<ToolCaller["callServerTool"]>();
  for (const result of results) fake.mockResolvedValueOnce(result);
  return { callServerTool: fake };
}

function framed(data: unknown, extra: Record<string, unknown> = {}): Result {
  return { structuredContent: { notice: "untrusted", untrusted_data: data, ...extra } };
}

function calls(fake: ReturnType<typeof caller>) {
  return fake.callServerTool.mock.calls.map((call) => call[0] as unknown);
}

const CERTIFICATE = {
  id: "c-1",
  cn: "xn--bcher-kva.de",
  cn_unicode: "bücher.de",
  altnames: ["www.xn--bcher-kva.de"],
  altnames_unicode: ["www.bücher.de"],
  package: { name: "cert_std_3_0_0" },
  status: "pending",
  step_nb: 4,
  dcv_method: "dns",
  dates: { started_at: "2026-01-01T00:00:00Z", ends_at: "2027-01-01T00:00:00Z" },
  renewable: false,
  reissuable: true,
  contact: "hidden",
};

describe("McpCertificatesApi", () => {
  it("lists the certificates through the model tool, in Unicode", async () => {
    const fake = caller(
      framed([CERTIFICATE, { id: "c-2", cn: "example.com", altnames: ["a.example.com", 3] }, 7], {
        page: 2,
        per_page: 10,
        total_count: 12,
      }),
      framed([]),
    );
    const api = new McpCertificatesApi(fake);

    const page = await api.certificates("Perso", 2, 10, "pending");
    const all = await api.certificates("Perso", 1, 25, "");

    expect(page.total).toBe(12);
    expect(page.page).toBe(2);
    expect(page.certificates).toEqual([
      {
        id: "c-1",
        commonName: "bücher.de",
        alternativeNames: ["www.bücher.de"],
        packageName: "cert_std_3_0_0",
        status: "pending",
        step: 4,
        dcvMethod: "dns",
        startsAt: "2026-01-01T00:00:00Z",
        endsAt: "2027-01-01T00:00:00Z",
        renewable: false,
        reissuable: true,
      },
      {
        id: "c-2",
        commonName: "example.com",
        alternativeNames: ["a.example.com"],
        packageName: null,
        status: null,
        step: null,
        dcvMethod: null,
        startsAt: null,
        endsAt: null,
        renewable: null,
        reissuable: null,
      },
    ]);
    expect(all).toEqual({ certificates: [], page: 1, perPage: 25, total: null });
    expect(calls(fake)).toEqual([
      {
        name: "certificate_list",
        arguments: { account: "Perso", page: 2, per_page: 10, status: "pending" },
      },
      { name: "certificate_list", arguments: { account: "Perso", page: 1, per_page: 25 } },
    ]);
  });

  it("reads one certificate and what to publish for its validation", async () => {
    const fake = caller(
      framed(CERTIFICATE),
      framed("odd"),
      framed({
        dcv_method: "dns",
        fqdns: ["bücher.de", 2],
        dns_records: [
          "_x.bücher.de CNAME y.sectigo.com",
          { name: "_y", type: "TXT", ttl: 300 },
          {},
          4,
        ],
      }),
      framed(null),
    );
    const api = new McpCertificatesApi(fake);

    expect((await api.certificate("Perso", "c-1")).commonName).toBe("bücher.de");
    await expect(api.certificate("Perso", "c-1")).rejects.toBeInstanceOf(CertificatesError);
    expect(await api.dcvParameters("Perso", "c-1")).toEqual({
      method: "dns",
      names: ["bücher.de"],
      records: ["_x.bücher.de CNAME y.sectigo.com", "_y TXT 300"],
    });
    expect(await api.dcvParameters("Perso", "c-1")).toEqual({
      method: null,
      names: [],
      records: [],
    });
    expect(calls(fake)[0]).toEqual({
      name: "certificate_details",
      arguments: { account: "Perso", certificate_id: "c-1" },
    });
    expect(calls(fake)[2]).toEqual({
      name: "certificate_dcv_details",
      arguments: { account: "Perso", certificate_id: "c-1" },
    });
  });

  it("rejects with the server message", async () => {
    const fake = caller({
      isError: true,
      content: [{ type: "text", text: "Gandi cannot be reached." }],
    });

    await expect(new McpCertificatesApi(fake).certificates("Perso", 1, 25)).rejects.toEqual(
      new CertificatesError("Gandi cannot be reached."),
    );
  });
});
