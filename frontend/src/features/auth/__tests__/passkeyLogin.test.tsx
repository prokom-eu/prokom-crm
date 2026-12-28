import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";
import { leaveTo } from "@/shared/navigation";

import { LoginFlow } from "../components/LoginFlow";
import type { Session } from "../server";
import { fakeApi, refuse } from "./fakeApi";

vi.mock("@/shared/navigation", () => ({ leaveTo: vi.fn() }));

const SESSION: Session = { state: "second_factor", methods: ["totp", "recovery_code", "passkey"] };
const OPTIONS = { publicKey: { challenge: "abc" } };
const CREDENTIAL = { id: "klucz", type: "public-key" };

function browserWith(get: () => Promise<unknown>) {
  vi.stubGlobal("PublicKeyCredential", {
    parseRequestOptionsFromJSON: (options: object) => ({ ...options, parsed: true }),
  });
  const asked = vi.fn(get);
  Object.defineProperty(navigator, "credentials", { configurable: true, value: { get: asked } });
  return asked;
}

function openAndUseKey(session = SESSION) {
  render(
    <Providers>
      <LoginFlow session={session} returnTo="/" sessionEnded={false} />
    </Providers>,
  );
  fireEvent.click(screen.getByRole("button", { name: "Klucz dostępu" }));
}

describe("klucz dostępu zamiast kodu", () => {
  beforeEach(() => {
    vi.mocked(leaveTo).mockClear();
  });
  afterEach(() => {
    Reflect.deleteProperty(navigator, "credentials");
  });

  it("wpuszcza po potwierdzeniu na urządzeniu", async () => {
    const asked = browserWith(() => Promise.resolve({ toJSON: () => CREDENTIAL }));
    const api = fakeApi({
      "POST auth/second-factor/passkey/options": OPTIONS,
      "POST auth/second-factor/passkey": { ...SESSION, state: "logged_in" },
    });

    openAndUseKey();

    await waitFor(() => {
      expect(leaveTo).toHaveBeenCalledWith("/");
    });
    expect(asked).toHaveBeenCalledWith({ publicKey: { challenge: "abc", parsed: true } });
    expect(api.bodies("POST auth/second-factor/passkey")).toEqual([{ credential: CREDENTIAL }]);
  });

  it("po rezygnacji zostaje na miejscu i proponuje kod", async () => {
    browserWith(() => Promise.reject(new DOMException("no", "NotAllowedError")));
    fakeApi({ "POST auth/second-factor/passkey/options": OPTIONS });

    openAndUseKey();

    expect(await screen.findByRole("alert")).toHaveTextContent(/Nie potwierdzono kluczem/);
    expect(leaveTo).not.toHaveBeenCalled();
  });

  it("klucz odrzucony przez serwer to nie zły kod", async () => {
    browserWith(() => Promise.resolve({ toJSON: () => CREDENTIAL }));
    fakeApi({
      "POST auth/second-factor/passkey/options": OPTIONS,
      "POST auth/second-factor/passkey": refuse(400, "invalid_second_factor"),
    });

    openAndUseKey();

    expect(await screen.findByRole("alert")).toHaveTextContent(/Nie potwierdzono kluczem/);
    expect(screen.queryByText(/Ten kod nie pasuje/)).not.toBeInTheDocument();
  });

  it("starej przeglądarce mówi, że kluczy nie obsługuje", async () => {
    vi.stubGlobal("PublicKeyCredential", undefined);
    fakeApi({ "POST auth/second-factor/passkey/options": OPTIONS });

    openAndUseKey();

    expect(await screen.findByRole("alert")).toHaveTextContent(/nie obsługuje kluczy/);
  });

  it("nie pokazuje się osobie, która klucza nie dodała", () => {
    render(
      <Providers>
        <LoginFlow session={{ ...SESSION, methods: ["totp"] }} returnTo="/" sessionEnded={false} />
      </Providers>,
    );

    expect(screen.queryByRole("button", { name: "Klucz dostępu" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /kod zapasowy/ })).not.toBeInTheDocument();
  });
});
