import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { leaveTo } from "@/shared/navigation";

import type { Session } from "../server";
import { fakeApi, refuse } from "./fakeApi";
import { fill, open, press } from "./loginScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

describe("pierwsze logowanie", () => {
  const ENROLLMENT: Session = { state: "enrollment", methods: [] };
  const codes = ["AAAA-BBBB-CCCC", "DDDD-EEEE-FFFF"];

  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
  });

  it("włącza telefon, pokazuje kody zapasowe i dopiero potem wpuszcza", async () => {
    const api = fakeApi({
      "POST auth/enrollment/totp": { secret: "ABCDEFGH", uri: "otpauth://totp/proba" },
      "POST auth/enrollment/totp/confirm": { codes },
    });
    open(ENROLLMENT);

    expect(await screen.findByRole("img", { name: /Kod QR/ })).toBeVisible();
    expect(screen.getByText("ABCD EFGH")).toBeVisible();
    fill("Sześć cyfr z telefonu", "123456");
    press("Włącz telefon");

    expect(await screen.findByText("AAAA-BBBB-CCCC")).toBeVisible();
    expect(leaveTo).not.toHaveBeenCalled();
    press("Mam je zapisane, wejdź do systemu");
    expect(leaveTo).toHaveBeenCalledWith("/wyglad");
    // Drugie pytanie unieważniłoby kod QR, który ktoś właśnie zeskanował.
    expect(api.bodies("POST auth/enrollment/totp")).toHaveLength(1);
  });

  it("zły kod zostawia ten sam kod QR", async () => {
    const api = fakeApi({
      "POST auth/enrollment/totp": { secret: "ABCDEFGH", uri: "otpauth://totp/proba" },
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
});
