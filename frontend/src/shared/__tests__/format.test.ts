import { describe, expect, it, vi } from "vitest";

import {
  formatDate,
  formatDay,
  formatMoney,
  formatPhone,
  formatQuantity,
  formatTime,
  formatWhen,
  momentToApi,
  momentToField,
  phoneLink,
} from "../format";

// why: na komputerze w Polsce błąd ze strefą przeszedłby niezauważony.
vi.stubEnv("TZ", "America/New_York");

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

describe("kiedy", () => {
  const now = new Date("2026-12-30T22:30:00Z");

  it.each([
    ["2026-12-30T22:45:00Z", "dziś 23:45"],
    ["2026-12-30T23:15:00Z", "jutro 00:15"],
    ["2026-12-29T22:59:00Z", "wczoraj 23:59"],
    ["2027-01-08T08:00:00Z", "pt 08.01 09:00"],
    ["2028-01-07T08:00:00Z", "pt 07.01.2028 09:00"],
  ])("%s to %s", (moment, expected) => {
    expect(plain(formatWhen(moment, now))).toBe(expected);
  });

  it("w dniu zmiany czasu jutro jest następnym dniem kalendarza", () => {
    const evening = new Date("2027-03-27T22:30:00Z");

    expect(plain(formatWhen("2027-03-28T21:00:00Z", evening))).toBe("jutro 23:00");
  });
});

describe("chwila z pola formularza", () => {
  it.each([
    ["2027-01-08T10:00", "2027-01-08T09:00:00.000Z"],
    ["2027-07-08T10:00", "2027-07-08T08:00:00.000Z"],
    // Zaraz po zmianie czasu na letni i na zimowy.
    ["2027-03-28T03:30", "2027-03-28T01:30:00.000Z"],
    ["2027-10-31T03:30", "2027-10-31T02:30:00.000Z"],
  ])("%s na zegarze firmy to %s", (typed, moment) => {
    expect(momentToApi(typed)).toBe(moment);
    expect(momentToField(moment)).toBe(typed);
  });

  it("puste pole zostaje puste, żeby odmówił serwer", () => {
    expect(momentToApi("")).toBe("");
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

it.each(["20277-01-08T10:00", "0202-01-08T10:00", "0002-01-08T10:00"])(
  "literówkę w roku %s ocenia serwer",
  (typed) => {
    expect(momentToApi(typed)).toBe(typed);
  },
);

describe("sam dzień", () => {
  it.each([
    ["2027-01-01", "1 stycznia 2027"],
    ["2027-10-31", "31 października 2027"],
  ])("%s to %s, bez przesunięcia przez strefę", (day, shown) => {
    expect(formatDay(day).replaceAll("\u00a0", " ")).toBe(shown);
  });
});

describe("ilość", () => {
  it.each([
    ["4", "4"],
    ["2.5", "2,5"],
    ["0.125", "0,125"],
  ])("%s to %s", (amount, shown) => {
    expect(formatQuantity(amount)).toBe(shown);
  });
});

describe("adres do dzwonienia", () => {
  it.each([
    ["600\u00a0000\u00a0000", "tel:+48600000000"],
    ["+48 600 000 000", "tel:+48600000000"],
    ["+421 900 000 000", "tel:+421900000000"],
  ])("%s daje %s", (phone, link) => {
    expect(phoneLink(phone)).toBe(link);
  });
});
