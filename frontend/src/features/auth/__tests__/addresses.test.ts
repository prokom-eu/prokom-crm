import { describe, expect, it } from "vitest";

import { loginAddress, safeReturn } from "../lib/addresses";

describe("powrót po zalogowaniu", () => {
  it.each(["/wyglad", "/klienci/7?karta=oferty", "/"])("wraca tam, gdzie ktoś był: %s", (path) => {
    expect(safeReturn(path)).toBe(path);
  });

  it.each([
    undefined,
    "",
    "wyglad",
    "https://zly.example.test/",
    "//zly.example.test",
    "/\\zly.example.test",
    "/\t/zly.example.test",
    "/a/..//zly.example.test",
    "javascript:alert(1)",
    "/logowanie?powrot=/logowanie",
    "/api/v1/files/1",
    "/api",
    "/%61pi/v1/files/1",
    "/API/v1/files/1",
    "/%E0%A4%A",
  ])("nie wyprowadza poza panel: %s", (path) => {
    expect(safeReturn(path)).toBe("/");
  });

  it("adres logowania pamięta miejsce i powód", () => {
    expect(loginAddress("/wyglad?a=1")).toBe("/logowanie?powrot=%2Fwyglad%3Fa%3D1");
    expect(loginAddress("/")).toBe("/logowanie");
    expect(loginAddress("/wyglad", { sessionEnded: true })).toBe(
      "/logowanie?powrot=%2Fwyglad&powod=koniec-sesji",
    );
  });
});
