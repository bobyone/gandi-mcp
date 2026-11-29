// SPDX-FileCopyrightText: 2026 bobyone
// SPDX-License-Identifier: GPL-2.0-or-later
import { describe, expect, it } from "vitest";
import {
  fromLocalInput,
  isLocalPart,
  isMailboxPassword,
  parseAliases,
  parseDestinations,
  toLocalInput,
} from "../../src/api/mail";

describe("mail values", () => {
  it("accepts a local part without spaces nor @", () => {
    expect(isLocalPart(" ada ")).toBe(true);
    expect(isLocalPart("a b")).toBe(false);
    expect(isLocalPart("a@b")).toBe(false);
    expect(isLocalPart("")).toBe(false);
    expect(isLocalPart("x".repeat(65))).toBe(false);
  });

  it("reads aliases one per line, a wildcard included", () => {
    expect(parseAliases(" info \n\n*\ninfo\r\nsales")).toEqual(["info", "*", "sales"]);
    expect(parseAliases("")).toEqual([]);
    expect(parseAliases("a@b")).toBeNull();
    expect(parseAliases(Array.from({ length: 101 }, (_, i) => `a${i}`).join("\n"))).toBeNull();
  });

  it("reads one to 100 destinations", () => {
    expect(parseDestinations("bob@example.org\n bob@example.org \nzoe@ex.net")).toEqual([
      "bob@example.org",
      "zoe@ex.net",
    ]);
    expect(parseDestinations(" ")).toBeNull();
    expect(parseDestinations("bob")).toBeNull();
    expect(parseDestinations(`${"x".repeat(60)}@${"y".repeat(200)}.org`)).toBeNull();
    expect(
      parseDestinations(Array.from({ length: 101 }, (_, i) => `a${i}@b.org`).join("\n")),
    ).toBeNull();
  });

  it("checks a password against the rules of Gandi", () => {
    expect(isMailboxPassword("Secret-123")).toBe(true);
    expect(isMailboxPassword("Écrit+456")).toBe(true);
    expect(isMailboxPassword("Se-12")).toBe(false);
    expect(isMailboxPassword("secret-123")).toBe(false);
    expect(isMailboxPassword("Secret-12x")).toBe(false);
    expect(isMailboxPassword("Secret1234")).toBe(false);
    expect(isMailboxPassword(`A-123${"x".repeat(200)}`)).toBe(false);
  });

  it("turns dates into local field values and back to UTC", () => {
    const local = toLocalInput("2026-12-24T18:00:00Z");
    expect(local).toMatch(/^2026-12-2[45]T\d{2}:00$/);
    expect(fromLocalInput(local)).toBe("2026-12-24T18:00:00Z");
    expect(toLocalInput(null)).toBe("");
    expect(toLocalInput("not a date")).toBe("");
    expect(fromLocalInput(" ")).toBeNull();
    expect(fromLocalInput("not a date")).toBeUndefined();
  });
});
