import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";

import { SystemStatus } from "../components/SystemStatus";

function stubServer(...answers: (() => Promise<Response>)[]) {
  const fetchStub = vi.fn<typeof fetch>();
  for (const answer of answers) fetchStub.mockImplementationOnce(answer);
  vi.stubGlobal("fetch", fetchStub);
  return fetchStub;
}

const working = () => Promise.resolve(Response.json({ status: "ok" }));
const broken = () => Promise.resolve(Response.json({}, { status: 503 }));
const offline = () => Promise.reject(new TypeError("Failed to fetch"));
const pending = () => new Promise<Response>(() => undefined);

function renderStatus() {
  render(
    <Providers>
      <SystemStatus />
    </Providers>,
  );
}

describe("stan systemu na stronie startowej", () => {
  it("mówi, że system działa, gdy serwer odpowiada", async () => {
    const fetchStub = stubServer(working);

    renderStatus();

    expect(await screen.findByText("System działa.")).toBeVisible();
    const request = fetchStub.mock.calls[0]?.[0] as Request;
    expect(new URL(request.url).pathname).toBe("/api/v1/health");
  });

  it("mówi, że sprawdza, zanim przyjdzie odpowiedź", () => {
    stubServer(pending);

    renderStatus();

    expect(screen.getByRole("status")).toHaveTextContent("Sprawdzam połączenie z systemem…");
  });

  it.each([
    ["serwer odpowiada błędem", broken],
    ["nie ma sieci", offline],
  ])("mówi, co zrobić, gdy %s", async (_case, answer) => {
    stubServer(answer);

    renderStatus();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Nie ma połączenia z systemem. Sprawdź internet i spróbuj ponownie.",
    );
  });

  it("sprawdza jeszcze raz po naciśnięciu przycisku", async () => {
    stubServer(broken, working);
    renderStatus();

    fireEvent.click(await screen.findByRole("button", { name: "Sprawdź ponownie" }));

    expect(await screen.findByText("System działa.")).toBeVisible();
  });
});
