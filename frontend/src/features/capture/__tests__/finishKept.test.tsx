import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { CHOICES } from "@/features/cases/__tests__/openCases";

import { write } from "./openCapture";
import { DRAFT, LIST, openDialog, openDrafts, page } from "./openDrafts";

vi.mock("../storage", () => import("./fakeStore"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/szybko",
  useSearchParams: () => new URLSearchParams(),
  useRouter: () => ({ push: vi.fn() }),
}));

const FINISH = "POST drafts/d1/finish";
type Window = Awaited<ReturnType<typeof openDialog>>;
const choose = (window: Window, ...names: string[]) => {
  for (const name of names) fireEvent.click(window.getByRole("radio", { name }));
};
const finish = (window: Window) => {
  fireEvent.click(window.getByRole("button", { name: "Dokończ" }));
};

describe("„Dokończ” niczego nie gubi", () => {
  it("dane nowego klienta zostają po sprawdzeniu, czy już go mamy", async () => {
    openDrafts();
    const window = await openDialog("Dokończ");
    choose(window, "Nowy klient");
    write("Nazwa", "Hotel Zmyślony");
    write("E-mail", "biuro@przyklad.pl");
    choose(window, "Znajdź klienta", "Nowy klient");

    expect(window.getByLabelText("Nazwa")).toHaveValue("Hotel Zmyślony");
    expect(window.getByLabelText("E-mail")).toHaveValue("biuro@przyklad.pl");
  });

  it("poprawiony NIP, tytuł i linia zostają po zmianie rodzaju tam i z powrotem", async () => {
    openDrafts();
    const window = await openDialog("Dokończ");
    write("O co chodzi", "Kamery w pensjonacie");
    choose(window, "Biznes", "Nowy klient");
    write("NIP", "1111111111");
    choose(window, "Osoba prywatna", "Firma", "Zadanie", "Sprawa");

    expect(window.getByLabelText("O co chodzi")).toHaveValue("Kamery w pensjonacie");
    expect(window.getByRole("radio", { name: "Biznes" })).toBeChecked();
    expect(window.getByLabelText("NIP")).toHaveValue("1111111111");
  });

  it("zdjęcie jest pod ręką, a rozpoznane dane mają „sprawdź”", async () => {
    openDrafts();
    const window = await openDialog("Dokończ");
    choose(window, "Klient");

    expect(window.getByRole("link", { name: "wizytowka.jpg" })).toBeVisible();
    expect(window.getByLabelText("NIP")).toHaveAccessibleDescription(/sprawdź/);
    expect(window.getByText(/Przepisz niżej to, co ważne/)).toBeVisible();
  });

  it("szkic zamknięty przez kogoś innego mówi o tym, choć zszedł z listy", async () => {
    openDrafts({
      [LIST]: [page(DRAFT), page()],
      [FINISH]: refuse(409, "draft_closed", { title: "Ten szkic jest już zamknięty." }),
    });
    const window = await openDialog("Dokończ");
    choose(window, "Biznes", "Uzupełnię później");
    write("O co chodzi", "Kamery");
    finish(window);

    expect(await screen.findByText("Nic nie czeka na dokończenie.")).toBeInTheDocument();
    expect(window.getByText("Ten szkic jest już zamknięty.")).toBeVisible();
    expect(window.getByLabelText("O co chodzi")).toHaveValue("Kamery");
  });

  it("uwaga serwera trafia pod pole nowego klienta", async () => {
    const errors = { "case.new_customer.phone": ["Podaj poprawny numer telefonu."] };
    openDrafts({ [FINISH]: refuse(400, "invalid", { errors }) });
    const window = await openDialog("Dokończ");
    choose(window, "Biznes", "Nowy klient");
    write("Nazwa", "Hotel Zmyślony");
    finish(window);

    await window.findByText("Podaj poprawny numer telefonu.");
    expect(window.getByLabelText("Telefon")).toHaveAccessibleDescription(
      "Podaj poprawny numer telefonu.",
    );
  });

  it("awaria przy wczytywaniu linii nie zabiera sprawy po cichu", async () => {
    // Drugi raz pyta samo okno, gdy się otwiera.
    const down = refuse(400, "invalid");
    openDrafts({ "GET cases/choices": [down, down, CHOICES] });
    const window = await openDialog("Dokończ");
    expect(await window.findByText(/nie da się założyć sprawy/)).toBeVisible();
    fireEvent.click(window.getByRole("button", { name: /jeszcze raz|ponownie/ }));

    expect(await window.findByRole("radio", { name: "Sprawa" })).toBeVisible();
  });
});
