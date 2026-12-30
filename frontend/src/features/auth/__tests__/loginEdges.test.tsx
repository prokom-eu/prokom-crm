import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { leaveTo } from "@/shared/navigation";

import type { Session } from "../server";
import { fakeApi, refuse } from "./fakeApi";
import { fill, NOBODY, open, press } from "./loginScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const AFTER_PASSWORD: Session = { state: "second_factor", methods: ["totp", "recovery_code"] };
const CODE = "Sześć cyfr z telefonu";

describe("logowanie, gdy coś idzie inaczej", () => {
  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
  });

  it("przyjęty kod idzie raz, choć ktoś kliknie znowu, zanim zmieni się strona", async () => {
    // Drugi ten sam kod zostawiłby w dzienniku ślad jak po kradzieży sesji.
    const api = fakeApi({
      "POST auth/second-factor/totp": { ...AFTER_PASSWORD, state: "logged_in" },
    });
    open(AFTER_PASSWORD);

    fill(CODE, "123456");
    press("Wejdź do systemu");
    press("Wejdź do systemu");
    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalled();
    });
    press("Wejdź do systemu");

    expect(api.bodies("POST auth/second-factor/totp")).toHaveLength(1);
  });

  it("adres, którego serwer nie przyjmuje, każe poprawić, a nie czekać", async () => {
    fakeApi({ "GET auth/session": NOBODY, "POST auth/login": refuse(400, "invalid") });
    open();

    fill("E-mail firmowy", "anna@prokom");
    fill("Hasło", "x");
    press("Dalej");

    expect(await screen.findByRole("alert")).toHaveTextContent(/Sprawdź, co jest wpisane/);
  });

  it("„Wróć” działa także bez sieci i stawia kursor w adresie", async () => {
    vi.stubGlobal("fetch", () => Promise.reject(new TypeError("Failed to fetch")));
    open(AFTER_PASSWORD);

    press("Wróć");

    await waitFor(() => {
      expect(screen.getByLabelText("E-mail firmowy")).toHaveFocus();
    });
  });

  it("zły kod zapasowy ma własną radę, a zmiana sposobu ją zdejmuje", async () => {
    fakeApi({ "POST auth/second-factor/recovery-code": refuse(400, "invalid_second_factor") });
    open(AFTER_PASSWORD);

    press("Nie mam telefonu, mam kod zapasowy");
    fill("Kod zapasowy", "AAAA-BBBB-CCCC");
    press("Wejdź do systemu");
    expect(await screen.findByText("Ten kod nie pasuje albo był już użyty.")).toBeVisible();
    press("Mam telefon, wpiszę kod z aplikacji");

    expect(screen.queryByText(/Ten kod nie pasuje/)).not.toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByLabelText(CODE)).toHaveFocus();
    });
  });
});
