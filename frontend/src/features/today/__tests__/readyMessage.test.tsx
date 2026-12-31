import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { goTo } from "@/features/cases/__tests__/address";

import { CASE, day, NOW, openToday, PROMISE, TASK, TODAY } from "./openToday";

vi.mock("next/navigation", () => import("@/features/cases/__tests__/address"));
beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: NOW });
  goTo("/dzis");
});
afterEach(() => {
  vi.useRealTimers();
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

  it("zostaje przy swojej sprawie, gdy na chwilę wyprzedzi ją inna", async () => {
    openToday({ [TODAY]: [day([CASE]), day([TASK, CASE]), day([CASE])] });
    const field = await screen.findByLabelText("Wiadomość do klienta");
    fireEvent.change(field, { target: { value: "Będę o 12." } });

    await act(() => vi.advanceTimersByTimeAsync(121_000));
    expect(await screen.findByRole("heading", { level: 2, name: TASK.title })).toBeVisible();
    await act(() => vi.advanceTimersByTimeAsync(121_000));

    expect(await screen.findByLabelText("Wiadomość do klienta")).toHaveValue("Będę o 12.");
  });

  it("nietknięta przestaje obiecywać termin, który minął", async () => {
    openToday({ [TODAY]: day([{ ...CASE, until: "2027-01-14T09:01:00Z" }]) });
    const field = await screen.findByLabelText<HTMLTextAreaElement>("Wiadomość do klienta");
    expect(field.value).toContain("najpóźniej");

    await act(() => vi.advanceTimersByTimeAsync(90_000));

    expect(field.value).toContain("przepraszamy");
  });
});
