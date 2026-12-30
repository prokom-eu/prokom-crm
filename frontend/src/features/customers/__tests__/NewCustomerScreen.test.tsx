import { fireEvent, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

import { NewCustomerScreen } from "../components/NewCustomerScreen";
import { button, fill, open } from "./openCustomers";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
const ADD = "POST customers";

const fillIn = async () => {
  await button("Dodaj klienta");
  fill("NIP", "1234563218");
  fill("Nazwa", "Hotel Zmyślony");
};

describe("nowy klient", () => {
  beforeEach(() => {
    push.mockClear();
  });

  it("zapisuje firmę z osobą i otwiera jej kartę", async () => {
    const api = open(<NewCustomerScreen />, { [ADD]: { id: "k1" } });
    await fillIn();
    fill("Imię", "Anna");
    fill("Telefon", "600 000 000");
    // Przeglądarka przy pisaniu wysyła `input`, a `change` dopiero po wyjściu z pola.
    fireEvent.input(screen.getByLabelText("Nazwa"), { target: { value: "Hotel Zmyślony SA" } });
    const preview = screen.getByRole("region", { name: "Podgląd karty" });
    await waitFor(() => {
      expect(preview).toHaveTextContent("Hotel Zmyślony SA");
    });

    fireEvent.click(await button("Dodaj klienta"));

    await waitFor(() => {
      expect(push).toHaveBeenCalledWith("/klienci/k1");
    });
    expect(api.bodies(ADD)).toEqual([
      {
        card: {
          kind: "COMPANY",
          name: "Hotel Zmyślony SA",
          nip: "1234563218",
          lines: ["BIZNES"],
          source: "UNKNOWN",
        },
        owner_id: ME.id,
        person: { first_name: "Anna", last_name: "", phone: "600 000 000", email: "" },
      },
    ]);
  });

  it("osoba prywatna nie ma pola NIP, a bez rozmówcy nic o nim nie wysyła", async () => {
    const api = open(<NewCustomerScreen />, { [ADD]: { id: "k1" } });
    await fillIn();

    fireEvent.click(screen.getByRole("radio", { name: "Osoba prywatna" }));
    expect(screen.queryByLabelText("NIP")).not.toBeInTheDocument();
    fireEvent.click(await button("Dodaj klienta"));

    await waitFor(() => {
      expect(api.bodies(ADD)).toMatchObject([{ card: { kind: "PERSON", nip: "" }, person: null }]);
    });
  });

  it("błąd staje przy polu, a powtórzony zapis ma ten sam klucz", async () => {
    const mistake = refuse(400, "invalid", { errors: { "card.nip": ["Sprawdź NIP."] } });
    const api = open(<NewCustomerScreen />, { [ADD]: [mistake, mistake] });
    await fillIn();

    fireEvent.click(await button("Dodaj klienta"));
    expect(await screen.findByText("Sprawdź NIP.")).toBeVisible();
    fireEvent.click(await button("Dodaj klienta"));

    await waitFor(() => {
      expect(api.keys(ADD)).toHaveLength(2);
    });
    expect(new Set(api.keys(ADD)).size).toBe(1);
    expect(push).not.toHaveBeenCalled();
  });

  it("bez prawa do zmian nie ma tego ekranu", async () => {
    open(<NewCustomerScreen />, {}, ["customers.view"]);

    await waitFor(() => {
      expect(screen.queryByRole("heading", { name: "Nowy klient" })).not.toBeInTheDocument();
    });
  });
});
