import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { done, fakeApi, refuse } from "@/features/auth/__tests__/fakeApi";
import { ConfirmationProvider } from "@/features/auth/components/ConfirmationProvider";
import { leaveTo } from "@/shared/navigation";

import { AccountScreen } from "../components/AccountScreen";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const ME = {
  id: "1",
  email: "anna@example.test",
  full_name: "Anna Testowa",
  role: "SALES",
  permissions: [],
  lines: [],
};
const LAPTOP = { id: "k1", name: "Laptop w biurze", created_at: "2027-01-14T09:00:00Z" };
const LOGGED_IN = { state: "logged_in", methods: ["totp", "recovery_code"] };
const confirmFirst = refuse(403, "confirmation_required");

function open(answers: Parameters<typeof fakeApi>[0]) {
  const api = fakeApi({ "GET auth/me": ME, "GET auth/passkeys": [[LAPTOP], []], ...answers });
  render(
    <Providers>
      <ConfirmationProvider>
        <AccountScreen />
      </ConfirmationProvider>
    </Providers>,
  );
  return api;
}
const press = (name: string | RegExp, inside = screen as Pick<typeof screen, "getByRole">) => {
  fireEvent.click(inside.getByRole("button", { name }));
};
async function confirmWithCode() {
  const dialog = await screen.findByRole("dialog", { name: "Potwierdź, że to Ty" });
  fireEvent.change(within(dialog).getByLabelText("Sześć cyfr z telefonu"), {
    target: { value: "123456" },
  });
  press("Potwierdź", within(dialog));
}

describe("moje konto", () => {
  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
  });
  afterEach(() => {
    Reflect.deleteProperty(navigator, "credentials");
  });

  it("pokazuje, kto jest zalogowany, i dodane klucze", async () => {
    open({});

    expect(await screen.findByText(/Anna Testowa/)).toBeVisible();
    expect(await screen.findByText("Laptop w biurze")).toBeVisible();
  });

  it("czynność wrażliwa prosi o kod, a potem kończy się sama", async () => {
    const api = open({
      "POST auth/recovery-codes": [confirmFirst, { codes: ["AAAA-BBBB-CCCC"] }],
      "GET auth/session": LOGGED_IN,
      "POST auth/second-factor/totp": LOGGED_IN,
    });

    press("Wydaj nowe kody");
    await confirmWithCode();

    expect(await screen.findByText("AAAA-BBBB-CCCC")).toBeVisible();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(api.bodies("POST auth/recovery-codes")).toHaveLength(2);
  });

  it("rezygnacja z potwierdzenia niczego nie robi i nie jest błędem", async () => {
    const api = open({
      "POST auth/recovery-codes": confirmFirst,
      "GET auth/session": LOGGED_IN,
    });

    press("Wydaj nowe kody");
    await screen.findByRole("dialog");
    press("Zamknij");

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(api.bodies("POST auth/recovery-codes")).toHaveLength(1);
  });

  it("inna odmowa nie prosi o potwierdzenie, tylko mówi, co zrobić", async () => {
    open({ "POST auth/recovery-codes": refuse(500, "error") });

    press("Wydaj nowe kody");

    expect(await screen.findByRole("alert")).toHaveTextContent(/Spróbuj za chwilę/);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("dodaje klucz pod podaną nazwą", async () => {
    const credential = { id: "nowy" };
    vi.stubGlobal("PublicKeyCredential", {
      parseRequestOptionsFromJSON: vi.fn(),
      parseCreationOptionsFromJSON: (options: object) => options,
    });
    const create = vi.fn(() => Promise.resolve({ toJSON: () => credential }));
    Object.defineProperty(navigator, "credentials", { configurable: true, value: { create } });
    const api = open({
      "POST auth/passkeys/options": { publicKey: { challenge: "abc" } },
      "POST auth/passkeys": LAPTOP,
    });

    fireEvent.change(screen.getByLabelText("Nazwa urządzenia"), { target: { value: "Telefon" } });
    press("Dodaj klucz");

    await waitFor(() => {
      expect(api.bodies("POST auth/passkeys")).toEqual([{ name: "Telefon", credential }]);
    });
    await waitFor(() => {
      expect(screen.getByLabelText("Nazwa urządzenia")).toHaveValue("");
    });
  });

  it("pyta, zanim usunie klucz", async () => {
    const api = open({ "DELETE auth/passkeys/k1": done });

    await screen.findByText("Laptop w biurze");
    press("Usuń klucz Laptop w biurze");
    expect(api.bodies("DELETE auth/passkeys/k1")).toHaveLength(0);
    press("Usuń", within(await screen.findByRole("dialog")));

    await waitFor(() => {
      expect(screen.queryByText("Laptop w biurze")).not.toBeInTheDocument();
    });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("usunięcie klucza też może wymagać potwierdzenia, w drugim oknie", async () => {
    open({
      "DELETE auth/passkeys/k1": [confirmFirst, done],
      "GET auth/session": LOGGED_IN,
      "POST auth/second-factor/totp": LOGGED_IN,
    });

    await screen.findByText("Laptop w biurze");
    press("Usuń klucz Laptop w biurze");
    press("Usuń", within(await screen.findByRole("dialog")));
    await confirmWithCode();

    await waitFor(() => {
      expect(screen.queryByText("Laptop w biurze")).not.toBeInTheDocument();
    });
  });

  it("wylogowanie kończy sesję i wczytuje stronę od nowa", async () => {
    const api = open({ "POST auth/logout": done });

    press("Wyloguj się");

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/logowanie");
    });
    expect(api.bodies("POST auth/logout")).toHaveLength(1);
  });

  it("nieudane wylogowanie nie udaje udanego", async () => {
    open({ "POST auth/logout": refuse(500, "error") });

    press("Wyloguj się");

    expect(await screen.findByRole("alert")).toHaveTextContent(/Spróbuj za chwilę/);
    expect(leaveTo).not.toHaveBeenCalled();
  });
});
