import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Providers } from "@/app/providers";

import { AppearanceForm } from "../components/AppearanceForm";
import { applyToPage } from "../lib/htmlAttributes";
import { USUAL_LOOK } from "../lib/preferences";

const page = document.documentElement;

/** Serwer, który pamięta zmiany, a odpowiada dopiero na znak. */
function stubServer() {
  const sent: unknown[] = [];
  const waiting: ((isSaved: boolean) => Promise<void>)[] = [];
  let saved: object = USUAL_LOOK;
  vi.stubGlobal("fetch", async (request: Request) => {
    const change = (await request.json()) as object;
    sent.push(change);
    return new Promise<Response>((resolve) => {
      waiting.push(async (isSaved) => {
        if (isSaved) saved = { ...saved, ...change };
        await act(async () => {
          resolve(isSaved ? Response.json(saved) : Response.json({}, { status: 500 }));
          await Promise.resolve();
        });
      });
    });
  });
  const answer = async (isSaved: boolean) => {
    await waitFor(() => {
      expect(waiting).not.toHaveLength(0);
    });
    await waiting.shift()?.(isSaved);
  };
  return { sent, answer };
}

function renderForm() {
  render(
    <Providers preferences={USUAL_LOOK}>
      <AppearanceForm />
    </Providers>,
  );
}

const choose = (name: string) => {
  fireEvent.click(screen.getByRole("radio", { name }));
};

describe("ekran „Wygląd”", () => {
  beforeEach(() => {
    applyToPage(page, USUAL_LOOK);
  });

  it("zmienia stronę od razu, a na serwer wysyła tylko to, co się zmieniło", async () => {
    const server = stubServer();
    renderForm();

    choose("Największa");

    await waitFor(() => {
      expect(page).toHaveAttribute("data-text", "largest");
    });
    expect(screen.getByRole("radio", { name: "Największa" })).toBeChecked();
    await server.answer(true);
    expect(server.sent).toEqual([{ text_size: "largest" }]);
  });

  it("zestaw przychodzi ze swoim trybem, a tryb można potem zmienić", async () => {
    const server = stubServer();
    renderForm();

    choose("Zmierzch");
    await server.answer(true);
    choose("Jasny");
    await server.answer(true);

    expect(server.sent).toEqual([{ palette: "dusk", theme: "dark" }, { theme: "light" }]);
    expect(page).toHaveAttribute("data-palette", "dusk");
    expect(page).toHaveAttribute("data-theme", "light");
  });

  it("wraca do poprzedniego wyglądu i mówi o tym, gdy zapis się nie udał", async () => {
    const server = stubServer();
    renderForm();

    choose("Ciemny");
    await server.answer(false);

    expect(await screen.findByText(/Nie udało się zapisać wyglądu/)).toBeVisible();
    await waitFor(() => {
      expect(page).toHaveAttribute("data-theme", "system");
    });
  });

  it("odpowiedź na pierwszą zmianę nie cofa drugiej", async () => {
    const server = stubServer();
    renderForm();

    choose("Ciemny");
    choose("Jasny");
    await waitFor(() => {
      expect(page).toHaveAttribute("data-theme", "light");
    });
    // Druga czeka na pierwszą, inaczej na serwerze mogłaby zostać przedostatnia decyzja.
    expect(server.sent).toEqual([{ theme: "dark" }]);
    await server.answer(true);

    expect(page).toHaveAttribute("data-theme", "light");
    await server.answer(true);
    expect(page).toHaveAttribute("data-theme", "light");
    expect(server.sent).toEqual([{ theme: "dark" }, { theme: "light" }]);
  });

  it("gdy żadna z dwóch zmian się nie zapisze, zostaje to, co ma serwer", async () => {
    const server = stubServer();
    renderForm();

    choose("Ciemny");
    choose("Jasny");
    await server.answer(false);
    await server.answer(false);

    await waitFor(() => {
      expect(page).toHaveAttribute("data-theme", "system");
    });
  });

  it("przywraca domyślny wygląd jednym przyciskiem", async () => {
    const server = stubServer();
    renderForm();
    choose("Ocean");
    await server.answer(true);

    fireEvent.click(screen.getByRole("button", { name: "Przywróć domyślny" }));
    await server.answer(true);

    expect(server.sent.at(-1)).toEqual({ palette: "forest", theme: "system", text_size: "normal" });
    expect(page).toHaveAttribute("data-palette", "forest");
  });
});
