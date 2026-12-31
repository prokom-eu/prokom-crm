import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { goTo } from "@/features/cases/__tests__/address";
import { CHOICES, missing, NIP } from "@/features/cases/__tests__/openCases";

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
    [CASE, "Klient dostał odpowiedź", "POST cases/c1/answer"],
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

  it("drugie kliknięcie z podwójnego nie trafia w to, co wskoczyło na to miejsce", async () => {
    const next = { ...TASK, id: "t2", title: "Zamówić rolki" };
    const call = "POST tasks/t2/done";
    const api = openToday({
      [TODAY]: [day([TASK, next]), day([next]), day([])],
      "POST tasks/t1/done": done,
      [call]: done,
    });

    fireEvent.click(await screen.findByRole("button", { name: `Zrobione: ${TASK.title}` }));
    await screen.findByRole("heading", { level: 2, name: next.title });
    const moved = screen.getByRole("button", { name: `Zrobione: ${next.title}` });
    fireEvent.click(moved);
    expect(api.bodies(call)).toHaveLength(0);

    await act(() => vi.advanceTimersByTimeAsync(600));
    fireEvent.click(moved);
    expect(await screen.findByText("Wszystko załatwione")).toBeVisible();
    expect(api.bodies(call)).toHaveLength(1);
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

  it("po konflikcie nie proponuje świeżych danych, gdy sprawy nie ma już w kolejce", async () => {
    const outdated = refuse(409, "version_conflict");
    openToday({ [TODAY]: [day([ANSWERED]), day([])], "PUT cases/c1/next-step": outdated });
    fireEvent.click(await screen.findByRole("button", { name: "Zmień następny krok" }));
    fireEvent.change(screen.getByLabelText("Co zrobić"), { target: { value: "Pomiar u klienta" } });

    fireEvent.click(screen.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByRole("alert")).toBeVisible();
    expect(await screen.findByText("Wszystko załatwione")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Wczytaj/ })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Co zrobić")).toHaveValue("Pomiar u klienta");
  });

  it("gdy etapów nie da się wczytać, mówi o tym i pozwala spróbować jeszcze raz", async () => {
    const choices = [refuse(404, "error"), CHOICES];
    openToday({ [TODAY]: day([ANSWERED]), "GET cases/choices": choices });

    fireEvent.click(await screen.findByRole("button", { name: "Wczytaj jeszcze raz" }));

    expect(await screen.findByRole("button", { name: /^Dalej: oferta/ })).toBeVisible();
  });

  it("bez prawa do zmian zostaje samo czytanie", async () => {
    openToday({ [TODAY]: day([CASE, TASK, FREE]) }, ["today.view"]);

    await screen.findByRole("heading", { level: 2, name: CASE.title });
    for (const word of ["Klient dostał odpowiedź", "Zrobione", "Biorę"])
      expect(screen.queryByRole("button", { name: new RegExp(word) })).not.toBeInTheDocument();
  });
});
