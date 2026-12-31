import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { goTo } from "@/features/cases/__tests__/address";

import { CASE, day, DRAFT, FREE, LATER, NOW, openToday, PROMISE, TASK, TODAY } from "./openToday";

vi.mock("next/navigation", () => import("@/features/cases/__tests__/address"));
beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: NOW });
  goTo("/dzis");
});
afterEach(() => {
  vi.useRealTimers();
});
const queue = async () => within(await screen.findByRole("list", { name: "Kolejka" }));
const strip = async () => within(await screen.findByRole("region", { name: "Wymaga reakcji" }));

describe("kolejka dnia", () => {
  it("KA 3: czytnik dostaje jedną listę w kolejności z serwera", async () => {
    openToday({ [TODAY]: day([CASE, DRAFT, PROMISE, FREE, TASK, LATER]) });

    const items = (await queue()).getAllByRole("listitem");

    const names = [CASE, DRAFT, PROMISE, FREE, TASK, LATER].map(({ title }) => title);
    expect(items).toHaveLength(names.length);
    names.forEach((name, at) => {
      expect(items[at]).toHaveTextContent(name);
    });
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Pięć spraw");
  });

  it("karta główna mówi, dlaczego teraz, ile zostało czasu i jak zadzwonić", async () => {
    openToday({ [TODAY]: day([CASE]) });

    expect(await screen.findByRole("heading", { level: 2, name: CASE.title })).toBeVisible();
    expect(screen.getByText("Czeka na odpowiedź")).toBeVisible();
    expect(screen.getByText("zostało 1 godz. 30 min")).toBeVisible();
    expect(screen.getByRole("link", { name: /Zadzwoń/ })).toHaveAttribute(
      "href",
      "tel:+48600000000",
    );
  });

  it("gdy wszystko załatwione, mówi to i pokazuje jutro oraz zrobione", async () => {
    const ready = { kind: "TASK" as const, id: "t5", title: "Przegląd kasy", case_id: null };
    openToday({ [TODAY]: day([LATER], { done: [ready] }) });

    expect(await screen.findByText("Wszystko załatwione")).toBeVisible();
    expect((await queue()).getByText(LATER.title)).toBeVisible();
    expect(screen.queryByRole("button", { name: /Zrobione/ })).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("list", { name: "Zrobione dziś" })).getByText("Przegląd kasy"),
    ).toBeVisible();
  });

  it("nowe zgłoszenie przychodzi samo i nie przedłuża sesji", async () => {
    const api = openToday({ [TODAY]: [day([TASK]), day([CASE, TASK])] });
    await screen.findByRole("heading", { level: 2, name: TASK.title });

    await act(() => vi.advanceTimersByTimeAsync(121_000));

    expect(await screen.findByRole("heading", { level: 2, name: CASE.title })).toBeVisible();
    const asked = api.sent.filter(({ call }) => call === TODAY);
    expect(asked.map(({ isInBackground }) => isInBackground)).toEqual([false, true]);
  });
});

describe("„Wymaga reakcji”", () => {
  it("liczy klientów, którzy czekają za długo", async () => {
    openToday({ [TODAY]: day([PROMISE], { reaction: { answers: 2, promises: 1, drafts: 5 } }) });

    const shown = await strip();
    expect(shown.getByText("2 klienci czekają na odpowiedź po terminie")).toBeVisible();
    expect(shown.getByText("1 obietnica po terminie")).toBeVisible();
    expect(shown.getByText("5 szkiców: klient czeka dziś")).toBeVisible();
  });

  it("KA 4: jest także wtedy, gdy nikt nie czeka, i nie ma czym go zamknąć", async () => {
    openToday({ [TODAY]: day([]) });

    const shown = await strip();
    expect(shown.getByText("Nikt nie czeka za długo")).toBeVisible();
    expect(shown.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("gotowa wiadomość", () => {
  it("kopiuje to, co ktoś poprawił, i niczego nie wysyła", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal("navigator", Object.assign(navigator, { clipboard: { writeText } }));
    const api = openToday({ [TODAY]: day([CASE]) });
    const field = await screen.findByLabelText("Wiadomość do klienta");

    fireEvent.change(field, { target: { value: "Dzień dobry, będę o 12." } });
    const before = api.sent.length;
    fireEvent.click(screen.getByRole("button", { name: "Kopiuj" }));

    expect(await screen.findByText(/^Skopiowane/)).toBeVisible();
    expect(writeText).toHaveBeenCalledWith("Dzień dobry, będę o 12.");
    expect(api.sent).toHaveLength(before);
  });

  it("odświeżanie nie zabiera wiadomości, którą ktoś właśnie pisze", async () => {
    const api = openToday({ [TODAY]: [day([CASE]), day([PROMISE, CASE])] });
    (await screen.findByLabelText("Wiadomość do klienta")).focus();

    await act(() => vi.advanceTimersByTimeAsync(121_000));

    expect(api.bodies(TODAY)).toHaveLength(1);
  });
});
