import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { goTo } from "./address";
import { openCases, page, press, SEARCH } from "./openCases";

vi.mock("next/navigation", () => import("./address"));
beforeEach(() => {
  goTo("/sprawy");
});

describe("nowa sprawa", () => {
  it("dodaje sprawę z klientem znalezionym po nazwie", async () => {
    const api = openCases({
      [SEARCH]: page([]),
      "POST cases": { id: "c9" },
      "POST customers/search": { rows: [{ id: "k1", name: "Hotel", city: "" }], has_more: false },
    });
    const dialog = await press("Nowa sprawa");
    fireEvent.change(dialog.getByLabelText("O co chodzi"), { target: { value: "Kamery" } });
    fireEvent.click(dialog.getByRole("radio", { name: "Biznes" }));
    fireEvent.change(dialog.getByLabelText("Klient"), { target: { value: "hot" } });
    fireEvent.click(await dialog.findByRole("button", { name: "Hotel" }));

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj sprawę" }));

    expect(await screen.findByText(/Sprawa dodana/)).toBeVisible();
    expect(api.bodies("POST cases")).toEqual([
      {
        line: "BIZNES",
        kind: "SALE",
        case: { title: "Kamery", description: "", customer_id: "k1", source: "UNKNOWN" },
      },
    ]);
    expect(api.keys("POST cases")[0]).toBeTruthy();
  });

  it("linię wybiera człowiek, bo potem nie da się jej zmienić", async () => {
    const api = openCases({ [SEARCH]: page([]) });
    const dialog = await press("Nowa sprawa");
    fireEvent.change(dialog.getByLabelText("O co chodzi"), { target: { value: "Kamery" } });

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj sprawę" }));

    expect(await dialog.findByText("Wybierz linię.")).toBeVisible();
    expect(api.bodies("POST cases")).toEqual([]);
  });

  it("awaria szukania klienta nie udaje, że go nie ma", async () => {
    openCases({ [SEARCH]: page([]), "POST customers/search": refuse(400, "error") });
    const dialog = await press("Nowa sprawa");

    fireEvent.change(dialog.getByLabelText("Klient"), { target: { value: "hot" } });

    expect(await dialog.findByRole("button", { name: "Wczytaj jeszcze raz" })).toBeVisible();
    expect(dialog.queryByText(/Nie ma takiego klienta/)).not.toBeInTheDocument();
  });
});
