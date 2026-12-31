import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { goTo } from "@/features/cases/__tests__/address";

import { COMPANY, day, FREE, NOW, openToday, OWNER, PEOPLE, TASK, TODAY } from "./openToday";

vi.mock("next/navigation", () => import("@/features/cases/__tests__/address"));
beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true, now: NOW });
  goTo("/dzis");
});
afterEach(() => {
  vi.useRealTimers();
});
describe("właściciel", () => {
  const people = {
    people: [
      { id: "1", name: "Paulina Próbna" },
      { id: "7", name: "Jan Próbny" },
    ],
  };

  it("przełącza na firmę i osobę, a wybór zostaje w adresie", async () => {
    const left = {
      case: { id: "c8", number: "S/1", title: "Porzucona" },
      owner_name: "Ola Próbna",
    };
    openToday(
      {
        [TODAY]: day([]),
        [PEOPLE]: people,
        [COMPANY]: day([{ ...TASK, person_id: "7", person_name: "Jan Próbny" }, FREE, TASK], {
          left_alone: [left],
        }),
        "GET today/people/7": day([]),
      },
      OWNER,
    );

    const whose = await screen.findByRole("combobox", { name: "Czyj dzień" });
    await screen.findByRole("option", { name: "Jan Próbny" });
    fireEvent.change(whose, { target: { value: "COMPANY" } });
    const alone = await screen.findByRole("list", { name: "Sprawy bez czynnego opiekuna" });
    expect(within(alone).getByRole("link")).toHaveAttribute("href", "/sprawy/c8");
    expect(screen.getByText(/Jeszcze niczyja/)).toBeVisible();
    expect(window.location.search).toBe("?kto=firma");

    fireEvent.change(whose, { target: { value: "7" } });
    expect(await screen.findByText("Nic już dziś nie czeka.")).toBeVisible();
    expect(window.location.search).toBe("?kto=7");
  });

  it("kto nie jest właścicielem, dostaje swój dzień także z cudzego adresu", async () => {
    goTo("/dzis?kto=firma");
    const api = openToday({ [TODAY]: day([]) });

    await screen.findByText("Wszystko załatwione");
    await waitFor(() => {
      expect(api.sent.map(({ call }) => call)).toContain(TODAY);
    });
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
    expect(api.sent.map(({ call }) => call)).not.toContain(COMPANY);
  });

  it("karta główna mówi, czyja to rzecz, a pole nie twierdzi, że to mój dzień", async () => {
    goTo("/dzis?kto=7");
    const his = { ...TASK, person_id: "7", person_name: "Jan Próbny" };
    openToday({ [PEOPLE]: refuse(503, "unavailable"), "GET today/people/7": day([his]) }, OWNER);

    expect(await screen.findByText("Jan Próbny")).toBeVisible();
    expect(screen.getByRole("combobox", { name: "Czyj dzień" })).toHaveDisplayValue(
      "Wybrana osoba",
    );
  });

  it("nieznana osoba to brak ekranu", async () => {
    goTo("/dzis?kto=9");
    openToday({ [PEOPLE]: people, "GET today/people/9": refuse(404, "record_denied") }, OWNER);

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });
});
