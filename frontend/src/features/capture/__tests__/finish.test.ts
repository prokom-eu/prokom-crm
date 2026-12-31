import { describe, expect, it } from "vitest";

import type { Process } from "@/features/cases/api";
import { ApiProblem } from "@/shared/api/problem";

import type { Draft } from "../api";
import { finishedOf, LONGEST, losesText, titleOf } from "../lib/finish";

const SALE = { line: "BIZNES", kind: "SALE", name: "Biznes: sprzedaż", stages: [] } as Process;
const DRAFT = { version: 3 } as Draft;
const finished = (fields: Record<string, string>) =>
  finishedOf((name) => fields[name] ?? "", DRAFT, [SALE]);
const CASE = { kind: "CASE", process: "BIZNES SALE", title: "Kamery", customer: "k1" };

function mistakesOf(fields: Record<string, string>) {
  try {
    finished(fields);
  } catch (error) {
    if (error instanceof ApiProblem) return Object.keys(error.errors);
  }
  return [];
}

describe("nazwa ze szkicu", () => {
  it.each([
    ["Oddzwonić do p. Nowaka na ul. Parkową", "Oddzwonić do p. Nowaka na ul. Parkową"],
    ["Firma Zmyślona sp. z o.o. chce sieć", "Firma Zmyślona sp. z o.o. chce sieć"],
    ["Kamery na parking\nplac z tyłu", "Kamery na parking"],
    ["Router za 1.200 zł", "Router za 1.200 zł"],
    ["", ""],
    ["a".repeat(300), "a".repeat(200)],
  ])("%s", (text, title) => {
    expect(titleOf({ text }, LONGEST.case)).toBe(title);
  });
});

describe("tekst, który nie przejdzie dalej", () => {
  it.each([
    ["CASE", "Kamery\nplac", false],
    ["TASK", "Oddzwonić", false],
    ["TASK", "Oddzwonić\nprosi o fakturę", true],
    ["CUSTOMER", "Kamery", true],
    ["CUSTOMER", "", false],
  ] as const)("%s: %s", (kind, text, isLost) => {
    expect(losesText({ text }, kind)).toBe(isLost);
  });
});

describe("w co zmienia się szkic", () => {
  it("sprawa rozpoznanego klienta bierze linię z procesu", () => {
    expect(finished(CASE)).toEqual({
      version: 3,
      case: { line: "BIZNES", kind: "SALE", title: "Kamery", description: "", customer_id: "k1" },
    });
  });

  it("nowy klient przy sprawie dostaje jej linię", () => {
    const { case: made } = finished({ ...CASE, customer: "NEW", name: "Hotel Zmyślony" }) as {
      case: { new_customer: object };
    };
    expect(made.new_customer).toMatchObject({ name: "Hotel Zmyślony", lines: ["BIZNES"] });
    expect(made).not.toHaveProperty("customer_id");
  });

  it("„Uzupełnię później” nie wpisuje żadnego klienta", () => {
    const made = finished({ ...CASE, customer: "LATER" });
    expect(made).not.toHaveProperty("case.customer_id");
    expect(made).not.toHaveProperty("case.new_customer");
  });

  it("termin zadania idzie z godziną i strefą", () => {
    const made = finished({
      kind: "TASK",
      title: "Oddzwoń",
      who: "1",
      until: "2027-01-04T15:00",
      customer: "FIND",
      customer_id: "k9",
    });
    // Godzina jest z zegara firmy, w jakiejkolwiek strefie pracuje urządzenie.
    expect(made).toMatchObject({
      task: { assignee_id: "1", customer_id: "k9", due_at: "2027-01-04T14:00:00.000Z" },
    });
  });

  it("brakujący wybór wskazuje swoje pole i nic nie wychodzi", () => {
    expect(mistakesOf({ ...CASE, process: "" })).toEqual(["process"]);
    expect(mistakesOf({ ...CASE, customer: "" })).toEqual(["customer"]);
    expect(mistakesOf({ ...CASE, customer: "FIND" })).toEqual(["customer_id"]);
  });
});
