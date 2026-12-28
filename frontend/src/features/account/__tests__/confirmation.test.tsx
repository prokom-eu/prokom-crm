import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { confirmFirst, confirmWithCode, LOGGED_IN, open, press } from "./accountScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const renew = () => screen.getByRole("button", { name: "Wydaj nowe kody" });

describe("ponowne potwierdzenie", () => {
  it("oddaje fokus przyciskowi, od którego się zaczęło", async () => {
    open({
      "POST auth/recovery-codes": [confirmFirst, { codes: ["AAAA-BBBB-CCCC"] }, confirmFirst],
      "GET auth/session": LOGGED_IN,
      "POST auth/second-factor/totp": LOGGED_IN,
    });

    renew().focus();
    fireEvent.click(renew());
    await confirmWithCode();
    await screen.findByText("AAAA-BBBB-CCCC");
    await waitFor(() => {
      expect(renew()).toHaveFocus();
    });

    fireEvent.click(renew());
    await screen.findByRole("dialog");
    press("Zamknij");
    await waitFor(() => {
      expect(renew()).toHaveFocus();
    });
  });

  it("jedno pytanie wystarcza dwóm czynnościom, które zaczęły się naraz", async () => {
    const api = open({
      "POST auth/recovery-codes": [confirmFirst, { codes: ["AAAA-BBBB-CCCC"] }],
      "POST auth/passkeys/options": [confirmFirst, refuse(500, "error")],
      "GET auth/session": LOGGED_IN,
      "POST auth/second-factor/totp": LOGGED_IN,
    });

    fireEvent.change(screen.getByLabelText("Nazwa urządzenia"), { target: { value: "Telefon" } });
    fireEvent.click(renew());
    press("Dodaj klucz");
    await confirmWithCode();

    expect(await screen.findByText("AAAA-BBBB-CCCC")).toBeVisible();
    await waitFor(() => {
      expect(api.bodies("POST auth/passkeys/options")).toHaveLength(2);
    });
    expect(api.bodies("POST auth/second-factor/totp")).toHaveLength(1);
    expect(renew()).not.toHaveAttribute("aria-busy");
  });

  it("gdy nie da się zapytać, następna czynność może zapytać znowu", async () => {
    open({
      "POST auth/recovery-codes": [confirmFirst, confirmFirst],
      "GET auth/session": [refuse(500, "error"), LOGGED_IN],
    });

    fireEvent.click(renew());
    await screen.findByRole("alert");
    fireEvent.click(renew());

    expect(await screen.findByRole("dialog", { name: "Potwierdź, że to Ty" })).toBeVisible();
  });
});

describe("kopiowanie kodów zapasowych", () => {
  const codes = { "POST auth/recovery-codes": { codes: ["AAAA-BBBB-CCCC", "DDDD-EEEE-FFFF"] } };
  const clipboard = (writeText: () => Promise<void>) => {
    const write = vi.fn(writeText);
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: write },
    });
    return write;
  };

  it("kopiuje wszystkie i mówi, że się udało", async () => {
    const write = clipboard(() => Promise.resolve());
    open(codes);
    fireEvent.click(renew());
    await screen.findByText("AAAA-BBBB-CCCC");

    press("Skopiuj kody");

    expect(await screen.findByText("Skopiowane")).toBeVisible();
    expect(write).toHaveBeenCalledWith("AAAA-BBBB-CCCC\nDDDD-EEEE-FFFF");
  });

  it("gdy przeglądarka odmówi, każe przepisać", async () => {
    clipboard(() => Promise.reject(new DOMException("no", "NotAllowedError")));
    open(codes);
    fireEvent.click(renew());
    await screen.findByText("AAAA-BBBB-CCCC");

    press("Skopiuj kody");

    expect(await screen.findByText(/Przepisz je/)).toBeVisible();
    expect(screen.queryByText("Skopiowane")).not.toBeInTheDocument();
  });
});
