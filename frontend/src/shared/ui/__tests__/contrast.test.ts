import { describe, expect, it } from "vitest";

import { contrast, type Mode, over, parseColor, TOKENS_CSS, tokensOf } from "./cssTokens";

// `:root` to marka zespołu z zestawem Las: wartości domyślne.
const SELECTORS = [
  ":root",
  ...[...TOKENS_CSS.matchAll(/^(\[data-(?:brand|palette)="\w+"\]) \{$/gm)].map(
    ([, set = ""]) => set,
  ),
];
const MODES: Mode[] = ["light", "dark"];
const SETS = SELECTORS.flatMap((set) => MODES.map((mode) => [set, mode] as const));

// docs/17-wyglad.md §2: text, and what it lies on.
const PAIRS = [
  ["ink", "bg"],
  ["ink", "card"],
  ["ink", "panel"],
  ["ink", "field"],
  ["ink-muted", "bg"],
  ["ink-muted", "card"],
  ["ink-muted", "panel"],
  ["ink-muted", "field"],
  ["primary-text", "primary-soft"],
  ["primary-text", "panel"],
  ["on-primary", "primary"],
  ["on-primary", "primary-2"],
  ["on-primary-muted", "primary"],
  ["on-primary-muted", "primary-2"],
  ["on-primary", "slab"],
  ["on-primary", "slab-2"],
  ["on-primary", "rail"],
  ["on-primary", "rail-2"],
  ["ok-text", "ok-bg"],
  ["warn-text", "warn-bg"],
  ["danger-text", "danger-bg"],
  ["danger-text", "panel"],
] as const;

it("sprawdza wszystkie marki i zestawy z pliku", () => {
  expect(SELECTORS).toHaveLength(8);
});

describe.each(SETS)("kontrast zestawu %s, tryb %s", (set, mode) => {
  const tokens = tokensOf(set, mode);
  const color = (name: string) => parseColor(tokens[name] ?? `brak tokenu --${name}`);
  const solid = (name: string) => over(color(name), color("bg"));

  it.each(PAIRS)("%s na %s ma co najmniej 4,5:1", (text, background) => {
    expect(contrast(solid(text), solid(background))).toBeGreaterThanOrEqual(4.5);
  });

  it("tekst na wyszarzonym przycisku ma co najmniej 4,5:1", () => {
    const button = over(color("neutral"), solid("card"));

    expect(contrast(color("ink"), button)).toBeGreaterThanOrEqual(4.5);
  });

  it("pasek postępu ma co najmniej 3:1", () => {
    expect(contrast(color("primary-text"), solid("track"))).toBeGreaterThanOrEqual(3);
  });

  it("obrys pola i fokus mają co najmniej 3:1", () => {
    expect(contrast(color("field-line"), solid("field"))).toBeGreaterThanOrEqual(3);
    expect(contrast(color("primary-text"), solid("bg"))).toBeGreaterThanOrEqual(3);
  });
});

describe("licznik kontrastu", () => {
  it.each([
    ["#000000", "#FFFFFF", 21],
    ["#777777", "#FFFFFF", 4.48],
  ])("%s na %s to %d:1", (text, background, expected) => {
    expect(contrast(parseColor(text), parseColor(background))).toBeCloseTo(expected, 2);
  });

  it("odrzuca wartość, która nie jest kolorem", () => {
    expect(() => parseColor("var(--ink)")).toThrow("Not a color");
    expect(() => tokensOf('[data-brand="none"]', "light")).toThrow("has no");
  });
});
