import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { leaveTo } from "@/shared/navigation";

import type { Session } from "../server";
import { done, fakeApi, refuse } from "./fakeApi";
import { fill, open, press } from "./loginScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

describe("pierwsze logowanie", () => {
  const ENROLLMENT: Session = { state: "enrollment", methods: [] };
  const SECRET = { secret: "ABCDEFGH", uri: "otpauth://totp/proba" };
  const codes = ["AAAA-BBBB-CCCC", "DDDD-EEEE-FFFF"];

  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
  });

  it("włącza telefon, pokazuje kody zapasowe i dopiero potem wpuszcza", async () => {
    const api = fakeApi({
      "POST auth/enrollment/totp": SECRET,
      "POST auth/enrollment/totp/confirm": { codes },
    });
    open(ENROLLMENT);

    expect(await screen.findByRole("img", { name: /Kod QR/ })).toBeVisible();
    expect(screen.getByText("ABCD EFGH")).toBeVisible();
    fill("Sześć cyfr z telefonu", "123456");
    press("Włącz telefon");

    expect(await screen.findByText("AAAA-BBBB-CCCC")).toBeVisible();
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Kody zapasowe" })).toHaveFocus();
    });
    expect(leaveTo).not.toHaveBeenCalled();
    press("Mam je zapisane, wejdź do systemu");
    expect(leaveTo).toHaveBeenCalledWith("/wyglad");
    // Drugie pytanie unieważniłoby kod QR, który ktoś właśnie zeskanował.
    expect(api.bodies("POST auth/enrollment/totp")).toHaveLength(1);
  });

  it("zły kod zostawia ten sam kod QR", async () => {
    const api = fakeApi({
      "POST auth/enrollment/totp": SECRET,
      "POST auth/enrollment/totp/confirm": refuse(400, "invalid_code"),
    });
    open(ENROLLMENT);
    await screen.findByRole("img", { name: /Kod QR/ });

    fill("Sześć cyfr z telefonu", "000000");
    press("Włącz telefon");

    await screen.findByText(/Ten kod nie pasuje/);
    expect(screen.getByRole("img", { name: /Kod QR/ })).toBeVisible();
    expect(api.bodies("POST auth/enrollment/totp")).toHaveLength(1);
  });

  it("„Wróć” zabiera kod QR z ekranu, żeby nie zeskanowała go następna osoba", async () => {
    const api = fakeApi({ "POST auth/enrollment/totp": SECRET, "POST auth/logout": done });
    open(ENROLLMENT);
    await screen.findByRole("img", { name: /Kod QR/ });

    press("Wróć");

    expect(await screen.findByLabelText("Hasło")).toBeVisible();
    expect(screen.queryByRole("img", { name: /Kod QR/ })).not.toBeInTheDocument();
    expect(api.bodies("POST auth/logout")).toHaveLength(1);
  });

  it("gdy minie czas, wraca do hasła i mówi dlaczego", async () => {
    fakeApi({
      "POST auth/enrollment/totp": SECRET,
      "POST auth/enrollment/totp/confirm": refuse(401, "not_authenticated"),
    });
    open(ENROLLMENT);
    await screen.findByRole("img", { name: /Kod QR/ });

    fill("Sześć cyfr z telefonu", "123456");
    press("Włącz telefon");

    expect(await screen.findByText(/Minęło 10 minut/)).toBeVisible();
  });

  it("gdy nie ma kodu QR, pozwala spróbować jeszcze raz", async () => {
    fakeApi({ "POST auth/enrollment/totp": [refuse(500, "error"), SECRET] });
    open(ENROLLMENT);

    await screen.findByRole("alert");
    press("Spróbuj ponownie");

    expect(await screen.findByRole("img", { name: /Kod QR/ })).toBeVisible();
  });

  it("telefon włączony mimo zgubionej odpowiedzi: wczytuje stronę od nowa", async () => {
    fakeApi({
      "POST auth/enrollment/totp": SECRET,
      "POST auth/enrollment/totp/confirm": refuse(409, "second_factor_exists"),
    });
    open(ENROLLMENT);
    await screen.findByRole("img", { name: /Kod QR/ });

    fill("Sześć cyfr z telefonu", "123456");
    press("Włącz telefon");

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/logowanie");
    });
  });
});
