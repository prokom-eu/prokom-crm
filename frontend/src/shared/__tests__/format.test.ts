import { describe, expect, it } from "vitest";

import { formatDate, formatMoney, formatPhone, formatTime } from "../format";

// why: Intl wstawia twarde spacje, żeby kwota nie łamała się w połowie. W teście czytamy zwykłe.
const plain = (text: string) => text.replaceAll(/[\u00a0\u202f]/g, " ");

describe("kwoty", () => {
  it.each([
    ["1849.00", "1 849,00 zł"],
    ["0.00", "0,00 zł"],
    ["1287300.50", "1 287 300,50 zł"],
    ["-12.30", "-12,30 zł"],
    // Więcej cyfr, niż mieści liczba w JavaScripcie: tekst nie może zgubić grosza.
    ["9007199254740993.01", "9 007 199 254 740 993,01 zł"],
  ])("%s to %s", (amount, expected) => {
    expect(plain(formatMoney(amount))).toBe(expected);
  });

  it("nie łamie się między cyframi i przed walutą", () => {
    expect(formatMoney("1849.00")).not.toContain(" ");
  });
});

describe("daty", () => {
  it("dzień z API pokazuje bez przesunięcia strefy", () => {
    expect(formatDate("2026-10-09")).toBe("pt 09.10.2026");
  });

  it("chwilę pokazuje na zegarze firmy, nie w UTC", () => {
    expect(formatDate("2026-12-28T23:30:00Z")).toBe("wt 29.12.2026");
    expect(formatTime("2026-12-28T23:30:00Z")).toBe("00:30");
  });
});

describe("telefon", () => {
  it.each([
    ["+48600000000", "600 000 000"],
    ["+420600000000", "+420600000000"],
    ["", ""],
  ])("%s to %s", (phone, expected) => {
    expect(plain(formatPhone(phone))).toBe(expected);
  });
});
