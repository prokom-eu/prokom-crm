import { describe, expect, it } from "vitest";

import { addressOf, customerOf, layOut, leftOf, messageFor, reasonOf } from "../lib/day";
import { texts } from "../texts";
import { ANSWERED, CASE, DRAFT, FREE, LATER, NOW, PROMISE, TASK } from "./openToday";

const tasks = (count: number) =>
  Array.from({ length: count }, (_, at) => ({ ...TASK, id: `t${String(at)}` }));

describe("układ", () => {
  it("KA 3: jedna karta główna, najwyżej cztery kafle, reszta w liście", () => {
    const laid = layOut([...tasks(7), LATER]);

    expect(laid.first?.id).toBe("t0");
    expect(laid.tiles.map(({ id }) => id)).toEqual(["t1", "t2", "t3", "t4"]);
    expect(laid.rest.map(({ id }) => id)).toEqual(["t5", "t6", "t9"]);
    expect(laid.count).toBe(7);
  });

  it("jutrzejsza rzecz nigdy nie jest kartą główną ani kaflem", () => {
    expect(layOut([LATER])).toMatchObject({ first: undefined, tiles: [], rest: [LATER], count: 0 });
    expect(layOut([TASK, LATER]).tiles).toEqual([]);
  });

  it.each([
    [1, "Jedna sprawa do końca dnia"],
    [3, "Trzy sprawy do końca dnia"],
    [5, "Pięć spraw do końca dnia"],
    [12, "12 spraw do końca dnia"],
    [22, "22 sprawy do końca dnia"],
    [25, "25 spraw do końca dnia"],
  ])("%s: %s", (count, title) => {
    expect(texts.title(count)).toBe(title);
  });
});

describe("powód i licznik", () => {
  it.each([
    [CASE, "Czeka na odpowiedź"],
    [{ ...CASE, situation: "FAULT" } as const, "Awaria czeka na odpowiedź"],
    [{ ...CASE, situation: "LATE", needs_reaction: true } as const, "Klient czeka za długo"],
    [ANSWERED, "Następny krok po terminie"],
    [PROMISE, "Obietnica po terminie"],
    [DRAFT, "Klient czeka dziś"],
  ])("%#: %s", (item, reason) => {
    expect(reasonOf(item)).toBe(reason);
  });

  it.each([
    ["2027-01-14T10:30:00Z", "zostało 1 godz. 30 min"],
    ["2027-01-14T09:05:00Z", "zostało 5 min"],
    ["2027-01-14T08:20:00Z", "40 min po terminie"],
    ["2027-01-15T09:00:00Z", "został 1 dzień"],
    ["2027-01-16T10:00:00Z", "zostały 2 dni"],
    ["2027-01-19T10:00:00Z", "zostało 5 dni"],
    ["2027-01-13T09:00:00Z", "1 dzień po terminie"],
    ["2027-01-10T09:00:00Z", "4 dni po terminie"],
  ])("%s: %s", (until, left) => {
    expect(leftOf({ ...CASE, until }, NOW)).toBe(left);
  });

  it("szkic nie ma terminu, tylko chwilę zapisania", () => {
    expect(leftOf(DRAFT, NOW)).toBe("zapisane dziś\u00a009:10");
  });
});

describe("dokąd i do kogo", () => {
  it("cudzego szkicu i cudzego zadania bez sprawy nie ma gdzie otworzyć", () => {
    expect(addressOf(CASE, "1")).toBe("/sprawy/c1");
    expect(addressOf(DRAFT, "1")).toBe("/szybko");
    expect(addressOf(TASK, "1")).toBe("/zadania");
    expect(addressOf(DRAFT, "2")).toBeUndefined();
    expect(addressOf(TASK, "2")).toBeUndefined();
  });

  it("ukryty klient jest nazwany ukrytym", () => {
    expect(customerOf({ ...FREE, has_hidden_customer: true })).toBe("Nie widzisz tego klienta");
    expect(customerOf(FREE)).toBe("");
  });

  it("nasz własny krok nie staje się obietnicą dla klienta", () => {
    for (const situation of ["SOON", "LATE", "TODAY"] as const)
      expect(messageFor({ ...CASE, situation }, "", NOW)).toBeUndefined();
  });

  it("wiadomość jest tylko wtedy, gdy czeka klient, i nie zdradza naszych notatek", () => {
    const secret = { title: "Trudny klient, liczyć 10% więcej" };
    const late = { ...CASE, ...secret, situation: "LATE", needs_reaction: true } as const;

    const waiting = messageFor({ ...CASE, ...secret }, "Paulina Próbna", NOW);
    expect(waiting).toContain("odpowiemy najpóźniej dziś\u00a011:30");
    for (const said of [waiting, messageFor(late, "Paulina Próbna", NOW)]) {
      expect(said).toContain("Paulina Próbna, PRO-KOM");
      expect(said).not.toContain("Trudny");
    }
    expect(messageFor(late, "", NOW)).toContain("przepraszamy");
    expect(messageFor({ ...PROMISE, ...secret }, "", NOW)).not.toContain("Trudny");
    for (const item of [ANSWERED, TASK, DRAFT]) expect(messageFor(item, "", NOW)).toBeUndefined();
  });
});
