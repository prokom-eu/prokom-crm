import { describe, expect, it } from "vitest";

import { areaAt, isAt, screensOf } from "../lib/screens";
import { MENU } from "./menuSample";

const paths = (screens: { path: string }[]) => screens.map(({ path }) => path);

describe("ekrany osoby", () => {
  it("to „Dziś” zamiast startu, pozycje z API i własne konto, bez powtórzeń", () => {
    expect(paths(screensOf(MENU))).toEqual([
      "/dzis",
      "/sprawy",
      "/klienci",
      "/oferty",
      "/konto",
      "/wyglad",
    ]);
  });

  it("bez odpowiedzi API zostaje start i własne konto", () => {
    expect(paths(screensOf(undefined))).toEqual(["/", "/konto", "/wyglad"]);
  });

  it("rozpoznaje obszar także na ekranie w głębi", () => {
    expect(areaAt(MENU, "/klienci/7")?.code).toBe("sales");
    expect(areaAt(MENU, "/klienci-inni")).toBeUndefined();
  });

  it("start jest otwarty tylko na starcie", () => {
    expect(isAt("/", "/klienci")).toBe(false);
    expect(isAt("/", "/")).toBe(true);
  });
});
