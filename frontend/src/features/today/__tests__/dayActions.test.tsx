import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { done } from "@/features/auth/__tests__/fakeApi";
import { goTo } from "@/features/cases/__tests__/address";
import { missing, NIP } from "@/features/cases/__tests__/openCases";

import { ANSWERED, CASE, day, FREE, NOW, openToday, PROMISE, TASK, TODAY } from "./openToday";

vi.mock("next/navigation", () => import("@/features/cases/__tests__/address"));
beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: NOW });
  goTo("/dzis");
});
afterEach(() => {
  vi.useRealTimers();
});

describe("jeden przycisk, który zmienia się z etapem", () => {
  it.each([
    [FREE, "Biorę", "POST cases/c2/take"],
    [CASE, "Odpowiedziałem", "POST cases/c1/answer"],
    [TASK, "Zrobione", "POST tasks/t1/done"],
    [PROMISE, "Dotrzymane", "POST promises/p1/kept"],
  ])("%#: %s", async (item, word, call) => {
    const api = openToday({ [TODAY]: [day([item]), day([])], [call]: done });

    fireEvent.click(await screen.findByRole("button", { name: `${word}: ${item.title}` }));

    expect(await screen.findByText("Wszystko załatwione")).toBeVisible();
    expect(api.bodies(call)).toHaveLength(1);
  });

  it("po odpowiedzi prowadzi do następnego etapu", async () => {
    const [call, moved] = ["PUT cases/c1/stage", { ...ANSWERED.progress, stage_id: "b2" }];
    const after = { ...ANSWERED, progress: moved } as typeof ANSWERED;
    const api = openToday({ [TODAY]: [day([ANSWERED]), day([after])], [call]: done });

    fireEvent.click(await screen.findByRole("button", { name: /^Dalej: oferta/ }));

    expect(await screen.findByRole("button", { name: /^Dalej: wdrożenie/ })).toBeVisible();
    expect(api.bodies(call)).toEqual([{ version: 3, stage_id: "b2", confirmed: [] }]);
  });

  it("gdy etap ma warunek, okno mówi, czego brakuje", async () => {
    openToday({ [TODAY]: day([ANSWERED]), "PUT cases/c1/stage": missing(NIP) });

    fireEvent.click(await screen.findByRole("button", { name: /^Dalej: oferta/ }));

    expect(await screen.findByText("Dodaj NIP klienta")).toBeVisible();
  });

  it("okno następnego kroku zostaje, choć sprawa zeszła z kolejki", async () => {
    openToday({ [TODAY]: [day([ANSWERED]), day([])] });
    fireEvent.click(await screen.findByRole("button", { name: "Zmień następny krok" }));
    fireEvent.change(screen.getByLabelText("Co zrobić"), { target: { value: "Pomiar u klienta" } });

    await act(() => vi.advanceTimersByTimeAsync(121_000));

    expect(await screen.findByText("Wszystko załatwione")).toBeInTheDocument();
    expect(screen.getByLabelText("Co zrobić")).toHaveValue("Pomiar u klienta");
  });

  it("bez prawa do zmian zostaje samo czytanie", async () => {
    openToday({ [TODAY]: day([CASE, TASK, FREE]) }, ["today.view"]);

    await screen.findByRole("heading", { level: 2, name: CASE.title });
    for (const word of ["Odpowiedziałem", "Zrobione", "Biorę"])
      expect(screen.queryByRole("button", { name: new RegExp(word) })).not.toBeInTheDocument();
  });
});
