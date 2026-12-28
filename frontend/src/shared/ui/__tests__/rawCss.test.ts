import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { COLOR_NAME, COLOR_VALUE } from "../../../../eslint/colors.mjs";

const TOKEN_ONLY = /^(?:color|.*-color|fill|stroke|font|font-family|.*radius)$/;
const MAY_HOLD_COLOR = /^(?:background|border|outline|.*shadow|filter|.*filter)/;
const NEUTRAL = /^(?:var\(--[\w-]+\)|inherit|none|transparent|currentColor)$/;

/** Deklaracje z kolorem, promieniem albo krojem wpisanym ręcznie. Zmienne wolno tylko czytać. */
function rawValues(css: string): string[] {
  const plain = css.replaceAll(/\/\*[\s\S]*?\*\//g, "");
  return [...plain.matchAll(/([\w-]+)\s*:\s*([^;{}]+);/g)]
    .filter(([, name = "", value = ""]) => {
      if (TOKEN_ONLY.test(name)) return !NEUTRAL.test(value.trim());
      const outsideTokens = value.replaceAll(/var\([^)]*\)/g, "");
      return (
        COLOR_VALUE.test(outsideTokens) ||
        (MAY_HOLD_COLOR.test(name) && COLOR_NAME.test(outsideTokens))
      );
    })
    .map(([declaration]) => declaration);
}

describe("arkusze CSS: wygląd tylko z tokenów", () => {
  it.each([
    "color: white;",
    "background: linear-gradient(red, var(--bg));",
    "box-shadow: 0 0 2px rgba(0, 0, 0, 0.5);",
    "outline: 3px solid #123456;",
    "font-family: Arial;",
    "border-top-left-radius: 8px;",
    "border-radius: calc(12px);",
  ])("odrzuca: %s", (declaration) => {
    expect(rawValues(`a { ${declaration} }`)).toEqual([declaration]);
  });

  it("przepuszcza zmienne", () => {
    expect(rawValues("a { color: var(--ink); border: 1px solid var(--red-line); }")).toEqual([]);
  });

  const sheets = readdirSync("src", { recursive: true, encoding: "utf8" }).filter(
    (name) => name.endsWith(".css") && !name.endsWith("tokens.css"),
  );

  it.each(sheets)("%s", (name) => {
    expect(rawValues(readFileSync(join("src", name), "utf8"))).toEqual([]);
  });
});
