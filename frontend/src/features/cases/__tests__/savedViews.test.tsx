import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import type { SavedView } from "../api";
import { goTo } from "./address";
import { button, column, HOTEL, openCases, page, press, SEARCH, VIEWS } from "./openCases";

vi.mock("next/navigation", () => import("./address"));

const WANTED = {
  name: "Moje w firmach",
  layout: "list",
  line: "BIZNES",
  whose: "MINE",
  state: "OPEN",
} as const;
const MINE: SavedView = { id: "v1", ...WANTED };
const SAVE = "PUT cases/views";
const cases = { [SEARCH]: page([HOTEL]) };
const none = { views: [] };
const one = { views: [MINE] };
const saved = async () => within(await screen.findByRole("radiogroup", { name: "Twoje widoki" }));

beforeEach(() => {
  goTo("/sprawy");
});

describe("zapisane widoki", () => {
  it("bez filtrów i bez widoków nie zajmują miejsca", async () => {
    openCases({ ...cases, [VIEWS]: none });
    await column("zapytanie");

    expect(screen.queryByRole("button", { name: "Zapisz ten widok" })).not.toBeInTheDocument();
    expect(screen.queryByRole("radiogroup", { name: "Twoje widoki" })).not.toBeInTheDocument();
  });

  it("dotknięcie ustawia układ i wszystkie filtry", async () => {
    goTo("/sprawy?stan=WON");
    const api = openCases({ ...cases, [VIEWS]: one });

    fireEvent.click((await saved()).getByRole("radio", { name: "Moje w firmach" }));

    expect(await screen.findByRole("table")).toBeVisible();
    expect(window.location.search).toBe("?widok=list&linia=BIZNES&czyje=MINE");
    expect(api.bodies(SEARCH).at(-1)).toEqual({ line: "BIZNES", owner_id: "1" });
    expect((await saved()).getByRole("radio", { name: "Moje w firmach" })).toBeChecked();
  });

  it("zapisuje to, co widać, bez szukanego tekstu", async () => {
    goTo("/sprawy?linia=BIZNES&czyje=MINE&widok=list");
    const api = openCases({ ...cases, [VIEWS]: [none, one], [SAVE]: done });
    fireEvent.change(await screen.findByRole("searchbox"), { target: { value: "Nowak" } });
    const dialog = await press("Zapisz ten widok");
    fireEvent.change(dialog.getByLabelText("Nazwa"), { target: { value: "Moje w firmach" } });

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Widok zapisany")).toBeVisible();
    expect(api.bodies(SAVE)).toEqual([WANTED]);
    expect((await saved()).getByRole("radio", { name: "Moje w firmach" })).toBeChecked();
  });

  it("widok ze wszystkich linii nie ma linii", async () => {
    goTo("/sprawy?stan=WON");
    const api = openCases({ ...cases, [SAVE]: done });
    const dialog = await press("Zapisz ten widok");
    fireEvent.change(dialog.getByLabelText("Nazwa"), { target: { value: "Wygrane" } });

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Widok zapisany")).toBeVisible();
    expect(api.bodies(SAVE)[0]).toMatchObject({ line: null, state: "WON", layout: "board" });
  });

  it("gdy jest ich za dużo, okno zostaje i mówi, co zrobić", async () => {
    goTo("/sprawy?stan=WON");
    const title = "Masz już 12 widoków. Usuń któryś, żeby zapisać nowy.";
    openCases({ ...cases, [SAVE]: refuse(409, "too_many_saved_views", { title }) });
    const dialog = await press("Zapisz ten widok");
    fireEvent.change(dialog.getByLabelText("Nazwa"), { target: { value: "Wygrane" } });

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    expect(await dialog.findByText(title)).toBeVisible();
    expect(dialog.getByLabelText("Nazwa")).toHaveValue("Wygrane");
  });

  it("usuwa widok, a filtry zostawia", async () => {
    goTo("/sprawy?widok=list&linia=BIZNES&czyje=MINE");
    const api = openCases({
      ...cases,
      [VIEWS]: [one, none],
      "DELETE cases/views/v1": done,
    });

    fireEvent.click(await button("Usuń ten widok"));

    expect(await screen.findByText("Widok usunięty")).toBeVisible();
    expect(api.bodies("DELETE cases/views/v1")).toHaveLength(1);
    expect(await button("Zapisz ten widok")).toBeVisible();
    expect(window.location.search).toBe("?widok=list&linia=BIZNES&czyje=MINE");
  });

  it("bez nich sprawy i filtry dalej działają", async () => {
    openCases({ ...cases, [VIEWS]: refuse(404, "not_found") });

    expect(await screen.findByText(/Nie udało się wczytać Twoich widoków/)).toBeVisible();
    expect(await column("zapytanie")).toBeVisible();
  });
});
