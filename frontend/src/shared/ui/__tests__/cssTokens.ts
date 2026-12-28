import { readFileSync } from "node:fs";
import { resolve } from "node:path";

export type Mode = "light" | "dark";
type Rgba = [red: number, green: number, blue: number, alpha: number];
type Tokens = Record<string, string>;

const LIGHT_DARK = /^light-dark\((.+),\s*((?:#|rgba?\().+)\)$/;

export const TOKENS_CSS = readFileSync(resolve("src/shared/ui/tokens.css"), "utf8");

/** Declarations of one selector, e.g. `:root` or `[data-palette="ocean"]`. */
function declarations(selector: string): Tokens {
  const start = TOKENS_CSS.indexOf(`\n${selector} {`);
  if (start < 0) throw new Error(`tokens.css has no ${selector}`);
  const body = TOKENS_CSS.slice(
    TOKENS_CSS.indexOf("{", start) + 1,
    TOKENS_CSS.indexOf("\n}", start),
  );
  const found = body.matchAll(/--([\w-]+):\s*([^;]+);/g);
  return Object.fromEntries([...found].map(([, name = "", value = ""]) => [name, value.trim()]));
}

/** What the browser computes for `<html>` with this attribute, in the given mode. */
export function tokensOf(selector: string, mode: Mode): Tokens {
  const usual = { ...declarations(":root"), ...declarations(`[data-palette="forest"]`) };
  const all = { ...usual, ...declarations(selector) };
  const pick = (value: string) => LIGHT_DARK.exec(value)?.[mode === "light" ? 1 : 2] ?? value;
  return Object.fromEntries(Object.entries(all).map(([name, value]) => [name, pick(value)]));
}

export function parseColor(value: string): Rgba {
  const hex = /^#([0-9a-f]{6})$/i.exec(value)?.[1];
  if (hex) {
    const byte = (at: number) => Number.parseInt(hex.slice(at, at + 2), 16);
    return [byte(0), byte(2), byte(4), 1];
  }
  const parts = /^rgba\((.+)\)$/.exec(value)?.[1]?.split(",").map(Number) ?? [];
  const [red, green, blue, alpha] = parts;
  if (red === undefined || green === undefined || blue === undefined || alpha === undefined)
    throw new Error(`Not a color: ${value}`);
  return [red, green, blue, alpha];
}

/** A partly transparent color laid on a solid one. */
export function over(top: Rgba, bottom: Rgba): Rgba {
  const mix = (at: 0 | 1 | 2) => top[at] * top[3] + bottom[at] * (1 - top[3]);
  return [mix(0), mix(1), mix(2), 1];
}

function luminance([red, green, blue]: Rgba): number {
  const linear = (byte: number) => {
    const part = byte / 255;
    return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue);
}

export function contrast(one: Rgba, other: Rgba): number {
  const [high = 0, low = 0] = [luminance(one), luminance(other)].sort((a, b) => b - a);
  return (high + 0.05) / (low + 0.05);
}
