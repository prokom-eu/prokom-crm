import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { Linter } from "eslint";
import tseslint from "typescript-eslint";
import { describe, expect, it } from "vitest";

import rule from "../../../../eslint/no-raw-design-values.mjs";

function problems(code: string) {
  const config = {
    files: ["**/*.tsx"],
    languageOptions: {
      parser: tseslint.parser as Linter.Parser,
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    plugins: { design: { rules: { "no-raw-values": rule } } },
    rules: { "design/no-raw-values": "error" as const },
  };
  return new Linter().verify(code, config, "Example.tsx").map((problem) => problem.message);
}

describe("reguła lint: wygląd tylko z tokenów", () => {
  it.each([
    ["kolor szesnastkowy", `<b className="bg-[#2E8B3D]" />`],
    ["kolor w stylu", `<b style={{ color: "red" }} />`],
    ["kolor funkcją", `<b style={{ boxShadow: "0 0 2px rgba(0,0,0,.5)" }} />`],
    ["kolor w szablonie", "const shadow = `0 0 ${size}px oklch(0.5 0.2 140)`;"],
    ["kolor z palety Tailwinda", `<b className="hover:text-red-500" />`],
    ["biały z Tailwinda", `<b className="flex bg-white" />`],
    ["kolor w atrybucie SVG", `<path fill="green" />`],
    ["promień liczbą", `<b className="rounded-[12px]" />`],
    ["promień z Tailwinda", `<b className="p-2 rounded-t-lg" />`],
    ["goły promień", `<b className="border rounded px-4" />`],
    ["promień w stylu", `<b style={{ borderRadius: 12 }} />`],
    ["krój w stylu", `<b style={{ fontFamily: "Arial" }} />`],
    ["krój klasą", `<b className="font-mono" />`],
  ])("odrzuca: %s", (_case, code) => {
    expect(problems(code)).toHaveLength(1);
  });

  it.each([
    ["klasy z tokenów", `<b className="rounded-card bg-primary text-on-primary font-bold" />`],
    ["zmienna CSS", `<b style={{ color: "var(--ink)" }} />`],
    ["wartość policzona", `<b style={{ width: size }} />`],
    ["brak koloru i kolor tekstu", `<path fill="none" stroke="currentColor" />`],
    ["zwykły tekst", `<a href="#menu">Oferta #12</a>`],
  ])("przepuszcza: %s", (_case, code) => {
    expect(problems(code)).toEqual([]);
  });
});

describe("arkusze CSS", () => {
  const sheets = readdirSync("src", { recursive: true, encoding: "utf8" }).filter(
    (name) => name.endsWith(".css") && !name.endsWith("tokens.css"),
  );

  it.each(sheets)("%s nie ma koloru ani promienia spoza tokenów", (name) => {
    const css = readFileSync(join("src", name), "utf8");

    expect(css).not.toMatch(
      /#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab)\(|border-radius:\s*\d/i,
    );
  });
});
