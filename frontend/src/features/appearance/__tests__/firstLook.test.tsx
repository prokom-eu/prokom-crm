import { onlineManager } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";

import { AppearanceForm } from "../components/AppearanceForm";
import { applyToPage } from "../lib/htmlAttributes";
import { type Preferences, USUAL_LOOK } from "../lib/preferences";

const page = document.documentElement;
const CHOSEN: Preferences = { ...USUAL_LOOK, theme: "dark", palette: "north" };

function open(preferences: Preferences | null, answer: () => Promise<Response>) {
  const fetchStub = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchStub);
  applyToPage(page, preferences ?? USUAL_LOOK);
  render(
    <Providers preferences={preferences}>
      <AppearanceForm />
    </Providers>,
  );
  return fetchStub;
}

const refusal = (status: number) => () => Promise.resolve(Response.json({}, { status }));

describe("wygląd po wejściu na stronę", () => {
  it("zostaje taki, jaki wpisał serwer, bez dodatkowego pytania", () => {
    const asked = open(CHOSEN, refusal(500));

    expect(page).toHaveAttribute("data-palette", "north");
    expect(page).toHaveAttribute("data-theme", "dark");
    expect(screen.getByRole("radio", { name: "Północ" })).toBeChecked();
    expect(asked).not.toHaveBeenCalled();
  });

  it("wraca do wybranego, gdy serwer strony nie zdążył go poznać", async () => {
    open(null, () => Promise.resolve(Response.json(CHOSEN)));

    await waitFor(() => {
      expect(page).toHaveAttribute("data-palette", "north");
    });
    expect(screen.getByRole("radio", { name: "Północ" })).toBeChecked();
  });
});

describe("rada po nieudanym zapisie", () => {
  afterEach(() => {
    onlineManager.setOnline(true);
  });

  it.each([
    ["wygasła sesja", refusal(401), /Zaloguj się/],
    ["serwer odmówił", refusal(500), /Spróbuj za chwilę/],
    ["nie ma sieci", () => Promise.reject(new TypeError("Failed to fetch")), /Sprawdź internet/],
  ])("pasuje do przyczyny: %s", async (_case, answer, advice) => {
    open(USUAL_LOOK, answer);

    fireEvent.click(screen.getByRole("radio", { name: "Ciemny" }));

    expect(await screen.findByText(advice)).toBeVisible();
  });

  it("pojawia się od razu także wtedy, gdy przeglądarka wie, że nie ma sieci", async () => {
    onlineManager.setOnline(false);
    open(USUAL_LOOK, () => Promise.reject(new TypeError("Failed to fetch")));

    fireEvent.click(screen.getByRole("radio", { name: "Ciemny" }));

    expect(await screen.findByText(/Sprawdź internet/)).toBeVisible();
  });
});
