import { describe, expect, it } from "vitest";

import { addressOf, boardsOf, dueOf, filtersFrom, NO_FILTERS, searchOf } from "../lib/cases";
import { CHOICES, FREE, HOTEL } from "./openCases";

const plain = (text: string) => text.replaceAll(/[\u00a0\u202f]/g, " ");
const NOW = new Date("2026-12-30T10:00:00Z");
const due = (at: string) => {
  const { tone, text } = dueOf({ ...HOTEL, next_step_at: at }, NOW);
  return [tone, plain(text)];
};

describe("filtry spraw", () => {
  it("adres pamięta filtry i widok, a zwykłych wartości nie powtarza", () => {
    const filters = { ...NO_FILTERS, view: "list", line: "BIZNES", whose: "FREE" } as const;

    expect(addressOf(NO_FILTERS)).toBe("/sprawy");
    expect(addressOf(filters)).toBe("/sprawy?widok=list&linia=BIZNES&czyje=FREE");
    expect(filtersFrom(new URL(addressOf(filters), "https://x.test").searchParams)).toEqual(
      filters,
    );
  });

  it("nieznana wartość w adresie nic nie filtruje", () => {
    const params = new URLSearchParams("widok=mapa&linia=INNA&czyje=9&stan=toString");

    expect(filtersFrom(params)).toEqual(NO_FILTERS);
  });

  it("pytanie do serwera ma tylko to, co wybrano", () => {
    expect(searchOf(NO_FILTERS, "", "1")).toEqual({});
    expect(searchOf({ ...NO_FILTERS, whose: "MINE", state: "WON" }, "kasa", "1")).toEqual({
      owner_id: "1",
      state: "WON",
      text: "kasa",
    });
    expect(searchOf({ ...NO_FILTERS, whose: "FREE", line: "SKLEPY" }, "", "1")).toEqual({
      only_to_take: true,
      line: "SKLEPY",
    });
  });

  it("widok nie zmienia pytania, więc tablica i lista pokazują te same sprawy", () => {
    const filters = { ...NO_FILTERS, line: "BIZNES" } as const;

    expect(searchOf({ ...filters, view: "list" }, "x", "1")).toEqual(
      searchOf({ ...filters, view: "board" }, "x", "1"),
    );
  });
});

describe("tablica", () => {
  it("każda sprawa jest w kolumnie swojego etapu, a proces bez spraw znika", () => {
    const boards = boardsOf(CHOICES.processes, [HOTEL, { ...FREE, stage_id: "b2" }]);

    expect(boards.map(({ name }) => name)).toEqual(["Biznes: sprzedaż"]);
    expect(boards[0]?.columns.map(({ rows }) => rows.map(({ id }) => id))).toEqual([
      ["c1"],
      ["c2"],
      [],
    ]);
  });
});

describe("znacznik na sprawie", () => {
  it.each([
    ["2026-12-30T09:59:00Z", ["danger", "po terminie: dziś 10:59"]],
    ["2026-12-30T12:00:00Z", ["warn", "dziś 13:00"]],
    ["2026-12-31T08:00:00Z", ["neutral", "jutro 09:00"]],
    ["2027-01-08T08:00:00Z", ["neutral", "pt 08.01 09:00"]],
  ])("następny krok %s", (at, expected) => {
    expect(due(at)).toEqual(expected);
  });

  it("sprawa bez opiekuna pokazuje, do kiedy obiecaliśmy odpowiedź", () => {
    const { tone, text } = dueOf({ ...FREE, answer_by: "2026-12-30T10:22:00Z" }, NOW);

    expect([tone, plain(text)]).toEqual(["warn", "odpowiedz do: dziś 11:22"]);
  });

  it("zamknięta sprawa mówi, jak się skończyła, i nie straszy terminem", () => {
    const old = { ...HOTEL, next_step_at: "2020-01-01T10:00:00Z" };

    expect(dueOf({ ...old, state: "WON" }, NOW)).toEqual({ tone: "ok", text: "wygrana" });
    expect(dueOf({ ...old, state: "LOST" }, NOW)).toEqual({ tone: "neutral", text: "przegrana" });
  });
});
