import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { leaveTo } from "@/shared/navigation";

import type { Session } from "../server";
import { done, fakeApi, refuse } from "./fakeApi";
import { fill, NOBODY, open, press } from "./loginScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const AFTER_PASSWORD: Session = { state: "second_factor", methods: ["totp", "recovery_code"] };
const LOGGED_IN: Session = { ...AFTER_PASSWORD, state: "logged_in" };

function givePassword(password = " Zielona Herbata ") {
  fill("E-mail firmowy", "anna@example.test");
  fill("Hasło", password);
  press("Dalej");
}

describe("logowanie", () => {
  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
    window.history.replaceState(null, "", "/logowanie");
  });

  it("hasło, potem kod z telefonu, a na końcu powrót tam, gdzie ktoś był", async () => {
    const api = fakeApi({
      "GET auth/session": NOBODY,
      "POST auth/login": AFTER_PASSWORD,
      "POST auth/second-factor/totp": LOGGED_IN,
    });
    open();

    givePassword();
    await screen.findByRole("heading", { name: "Kod z aplikacji" });
    await waitFor(() => {
      expect(screen.getByLabelText("Sześć cyfr z telefonu")).toHaveFocus();
    });
    fill("Sześć cyfr z telefonu", "123 456");
    press("Wejdź do systemu");

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/wyglad");
    });
    // Najpierw pytanie o sesję, bo ono ustawia token CSRF. Spacje w haśle są jego częścią.
    expect(api.sent.map(({ call }) => call).slice(0, 2)).toEqual([
      "GET auth/session",
      "POST auth/login",
    ]);
    expect(api.bodies("POST auth/login")).toEqual([
      { email: "anna@example.test", password: " Zielona Herbata " },
    ]);
    expect(api.bodies("POST auth/second-factor/totp")).toEqual([{ code: "123456" }]);
  });

  it("po złym haśle zostaje adres, a komunikat nie zdradza, co było złe", async () => {
    fakeApi({ "GET auth/session": NOBODY, "POST auth/login": refuse(400, "invalid_credentials") });
    open();

    givePassword();

    expect(await screen.findByRole("alert")).toHaveTextContent("Adres albo hasło się nie zgadza.");
    expect(screen.getByLabelText("E-mail firmowy")).toHaveValue("anna@example.test");
    await waitFor(() => {
      expect(screen.getByLabelText("Hasło")).toHaveFocus();
    });
  });

  it.each([
    [refuse(429, "too_many_attempts", { retry_after: 840 }), "Za dużo prób. Spróbuj za 14 minut."],
    [refuse(429, "too_many_attempts", { retry_after: 20 }), "Za dużo prób. Spróbuj za minutę."],
    [refuse(500, "error"), "Coś nie zadziałało po naszej stronie. Spróbuj za chwilę."],
    [() => Response.error(), "Coś nie zadziałało po naszej stronie. Spróbuj za chwilę."],
  ])("mówi, co zrobić, gdy logowanie się nie uda", async (answer, advice) => {
    fakeApi({ "GET auth/session": NOBODY, "POST auth/login": answer });
    open();

    givePassword();

    expect(await screen.findByRole("alert")).toHaveTextContent(advice);
  });

  it("bez sieci radzi sprawdzić internet", async () => {
    vi.stubGlobal("fetch", () => Promise.reject(new TypeError("Failed to fetch")));
    open();

    givePassword();

    expect(await screen.findByRole("alert")).toHaveTextContent("Sprawdź internet");
  });

  it("pokazuje i ukrywa hasło", () => {
    open();

    press("Pokaż hasło");
    expect(screen.getByLabelText("Hasło")).toHaveAttribute("type", "text");
    press("Ukryj hasło");
    expect(screen.getByLabelText("Hasło")).toHaveAttribute("type", "password");
  });

  it("zły kod czyści pole i pozwala wpisać następny", async () => {
    fakeApi({ "POST auth/second-factor/totp": refuse(400, "invalid_second_factor") });
    open(AFTER_PASSWORD);

    fill("Sześć cyfr z telefonu", "000000");
    press("Wejdź do systemu");

    await screen.findByText(/Ten kod nie pasuje/);
    await waitFor(() => {
      expect(screen.getByLabelText("Sześć cyfr z telefonu")).toHaveFocus();
    });
    expect(screen.getByLabelText("Sześć cyfr z telefonu")).toHaveValue("");
    expect(leaveTo).not.toHaveBeenCalled();
  });

  it("bez telefonu wpuszcza kod zapasowy", async () => {
    const api = fakeApi({ "POST auth/second-factor/recovery-code": LOGGED_IN });
    open(AFTER_PASSWORD);

    press("Nie mam telefonu, mam kod zapasowy");
    fill("Kod zapasowy", "ABCD-EFGH-JKLM");
    press("Wejdź do systemu");

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/wyglad");
    });
    expect(api.bodies("POST auth/second-factor/recovery-code")).toEqual([
      { code: "ABCD-EFGH-JKLM" },
    ]);
  });

  it("gdy minie czas na kod, wraca do hasła i mówi dlaczego", async () => {
    fakeApi({ "POST auth/second-factor/totp": refuse(401, "not_authenticated") });
    open(AFTER_PASSWORD);

    fill("Sześć cyfr z telefonu", "123456");
    press("Wejdź do systemu");

    expect(await screen.findByText(/Minęło 10 minut/)).toBeVisible();
    expect(screen.getByLabelText("Hasło")).toBeVisible();
  });

  it("„Wróć” kończy rozpoczęte logowanie także na serwerze", async () => {
    const api = fakeApi({ "POST auth/logout": done });
    open(AFTER_PASSWORD);

    press("Wróć");

    expect(await screen.findByLabelText("Hasło")).toBeVisible();
    expect(api.sent.map(({ call }) => call)).toEqual(["POST auth/logout"]);
  });

  it("mówi, że sesja się skończyła", () => {
    open(NOBODY, true);

    expect(screen.getByText(/Sesja się skończyła/)).toBeVisible();
  });
});
