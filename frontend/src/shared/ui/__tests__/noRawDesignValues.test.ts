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
    ["kolor z samych cyfr", `<b className="bg-[#123456]" />`],
    ["kolor jako cała wartość", `const line = "#123456";`],
    ["kolor nazwany w klasie", `<b className="bg-[red]" />`],
    ["kolor właściwością w klasie", `<b className="[color:red]" />`],
    ["kolor w stylu", `<b style={{ color: "red" }} />`],
    ["kolor zależny od stanu", `<b style={{ color: isLate ? "red" : "var(--ink)" }} />`],
    ["kolor zapasowy", `<b style={{ background: chosen ?? "white" }} />`],
    ["kolor w obiekcie poza stylem", `const look = { color: "red" };`],
    ["kolor w obramowaniu", `<b style={{ border: "1px solid red" }} />`],
    ["kolor w cieniu", `<b style={{ boxShadow: "0 0 4px black" }} />`],
    ["kolor funkcją", `<b style={{ boxShadow: "0 0 2px rgba(0,0,0,.5)" }} />`],
    ["kolor w szablonie", "const shadow = `0 0 ${size}px oklch(0.5 0.2 140)`;"],
    ["kolor z palety Tailwinda", `<b className="hover:text-red-500" />`],
    ["biały z Tailwinda", `<b className="flex bg-white" />`],
    ["kolor w atrybucie SVG", `<path fill="green" />`],
    ["kolor w wyrażeniu SVG", `<path fill={isOn ? "green" : "none"} />`],
    ["promień liczbą", `<b className="rounded-[12px]" />`],
    ["promień właściwością w klasie", `<b className="[border-radius:12px]" />`],
    ["promień z Tailwinda", `<b className="p-2 rounded-t-lg" />`],
    ["goły promień", `<b className="border rounded px-4" />`],
    ["promień w stylu", `<b style={{ borderRadius: 12 }} />`],
    ["promień zapasowy", `<b style={{ borderRadius: size ?? 12 }} />`],
    ["promień szablonem", "<b style={{ borderRadius: `12px` }} />"],
    ["promień w obiekcie poza stylem", `const look = { borderRadius: 12 };`],
    ["krój w stylu", `<b style={{ fontFamily: "Arial" }} />`],
    ["krój klasą", `<b className="font-mono" />`],
    ["krój właściwością w klasie", `<b className="[font-family:Arial]" />`],
  ])("odrzuca: %s", (_case, code) => {
    expect(problems(code)).toHaveLength(1);
  });

  it.each([
    ["klasy z tokenów", `<b className="rounded-card bg-primary text-on-primary font-bold" />`],
    ["zmienna CSS", `<b style={{ color: "var(--ink)" }} />`],
    ["zmienna w szablonie", "<b style={{ color: `var(--${name})` }} />"],
    ["wartość policzona", `<b style={{ width: size }} />`],
    ["brak koloru i kolor tekstu", `<path fill="none" stroke="currentColor" />`],
    ["numer w tekście", `<a href="#menu" title="Oferta #123 wysłana">Oferta #12</a>`],
    ["numer w zdaniu", `const text = "Sprawa #1024";`],
    ["nazwa wariantu", `const tones = { onColor: "bg-on-primary text-primary-deep" };`],
    ["pole o tej samej nazwie", `const columns = { color: "Kolor obudowy" };`],
  ])("przepuszcza: %s", (_case, code) => {
    expect(problems(code)).toEqual([]);
  });
});
