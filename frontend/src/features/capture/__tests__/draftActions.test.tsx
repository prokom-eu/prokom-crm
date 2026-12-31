import { fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { write } from "./openCapture";
import { DRAFT, drafts, LIST, openDialog, openDrafts, page } from "./openDrafts";

const push = vi.fn();
vi.mock("../storage", () => import("./fakeStore"));
vi.mock("next/navigation", () => ({
  usePathname: () => "/szybko",
  useSearchParams: () => new URLSearchParams(),
  useRouter: () => ({ push }),
}));

const FINISH = "POST drafts/d1/finish";
const OTHERS = {
  ...DRAFT,
  id: "d2",
  text: "Drukarka w biurze",
  holder_id: "7",
  holder_name: "Jan Próbny",
};
type Window = Awaited<ReturnType<typeof openDialog>>;
const press = (window: Window, name: string) => {
  fireEvent.click(window.getByRole("button", { name }));
};
const choose = (window: Window, name: string) => {
  fireEvent.click(window.getByRole("radio", { name }));
};

beforeEach(() => {
  push.mockClear();
});

describe("„Dokończ”", () => {
  it("robi sprawę z rozpoznanym klientem i prowadzi na jej kartę", async () => {
    const api = openDrafts({ [FINISH]: { kind: "case", id: "c9" } });
    const window = await openDialog("Dokończ");
    expect(window.getByLabelText("O co chodzi")).toHaveValue("Pan z pensjonatu chce kamery");
    choose(window, "Biznes");
    choose(window, "Pensjonat Zmyślony");
    press(window, "Dokończ");

    expect(await screen.findByText("Szkic dokończony")).toBeVisible();
    expect(api.bodies(FINISH)).toEqual([
      {
        version: 1,
        case: {
          line: "BIZNES",
          kind: "SALE",
          title: "Pan z pensjonatu chce kamery",
          description: "Pan z pensjonatu chce kamery",
          customer_id: "k1",
        },
      },
    ]);
    expect(api.keys(FINISH)[0]).toBeTruthy();
    expect(push).toHaveBeenCalledWith("/sprawy/c9");
  });

  it("nie zgaduje klienta z numeru: trzeba go wskazać", async () => {
    const api = openDrafts();
    const window = await openDialog("Dokończ");
    choose(window, "Biznes");
    press(window, "Dokończ");

    expect(await window.findByText("Wybierz klienta albo „Uzupełnię później”.")).toBeVisible();
    expect(api.bodies(FINISH)).toEqual([]);
  });

  it("nowy klient dostaje numer i NIP ze szkicu", async () => {
    const api = openDrafts({ [FINISH]: { kind: "customer", id: "k5" } });
    const window = await openDialog("Dokończ");
    choose(window, "Klient");
    write("Nazwa", "Pensjonat Nowy");
    fireEvent.click(window.getByRole("checkbox", { name: "Biznes" }));
    press(window, "Dokończ");

    expect(await screen.findByText("Szkic dokończony")).toBeVisible();
    expect(api.bodies(FINISH)[0]).toMatchObject({
      customer: { name: "Pensjonat Nowy", nip: "1234563218", lines: ["BIZNES"] },
    });
    expect(push).toHaveBeenCalledWith("/klienci/k5");
  });

  it("pokazuje tylko to, co ta osoba może założyć", async () => {
    openDrafts({}, ["capture.use", "customers.view", "customers.edit"]);
    const window = await openDialog("Dokończ");
    expect(window.getByRole("radio", { name: "Klient" })).toBeVisible();
    expect(window.queryByRole("radio", { name: "Sprawa" })).not.toBeInTheDocument();
    expect(window.queryByRole("radio", { name: "Zadanie" })).not.toBeInTheDocument();
  });
});

describe("pozostałe czynności", () => {
  it("odrzucenie wysyła powód i wersję z ekranu", async () => {
    const api = openDrafts({ [LIST]: [page(DRAFT), page()], "POST drafts/d1/reject": done });
    const window = await openDialog("Odrzuć");
    write("Powód", "pomyłka");
    press(window, "Odrzuć");

    expect(await screen.findByText("Nic nie czeka na dokończenie.")).toBeVisible();
    expect(api.bodies("POST drafts/d1/reject")).toEqual([{ version: 1, reason: "pomyłka" }]);
  });

  it("przekazanie pokazuje tylko innych", async () => {
    const holders = [
      { id: DRAFT.holder_id, name: "Anna Testowa", lines: [] },
      { id: "7", name: "Jan Próbny", lines: ["BIZNES"] },
    ];
    const api = openDrafts({ "GET drafts/holders": { holders }, "PUT drafts/d1/holder": done });
    const window = await openDialog("Przekaż");
    fireEvent.click(await window.findByRole("radio", { name: "Jan Próbny" }));
    expect(window.queryByRole("radio", { name: "Anna Testowa" })).not.toBeInTheDocument();
    press(window, "Przekaż");

    expect(await screen.findByText("Szkic przekazany")).toBeVisible();
    expect(api.bodies("PUT drafts/d1/holder")).toEqual([{ holder_id: "7" }]);
  });

  it("poprawienie szkicu, który ktoś zmienił, daje świeże dane zamiast je kasować", async () => {
    openDrafts({
      [LIST]: [page(DRAFT), page({ ...DRAFT, version: 2, text: "Nowa treść" })],
      "PUT drafts/d1": refuse(409, "draft_changed"),
    });
    const window = await openDialog("Popraw");
    press(window, "Zapisz");

    fireEvent.click(await window.findByRole("button", { name: "Wczytaj aktualne dane" }));
    expect(window.getByLabelText("Kto i czego potrzebuje")).toHaveValue("Nowa treść");
  });

  it("godzina przypomnień się zmienia", async () => {
    const api = openDrafts({ "PUT drafts/reminder-hour": done });
    expect(await screen.findByText(/przypominamy Ci o 16:00/)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Zmień godzinę" }));
    write("Godzina", "14:30");
    fireEvent.click(screen.getByRole("button", { name: "Zapisz" }));

    expect(await screen.findByText("Godzina zapisana")).toBeVisible();
    expect(api.bodies("PUT drafts/reminder-hour")).toEqual([{ at: "14:30" }]);
  });
});

describe("zapomniane szkice", () => {
  const FORGOTTEN = "GET drafts/forgotten";

  it("właściciel systemu widzi cudze i może je przekazać", async () => {
    openDrafts({ [FORGOTTEN]: page(DRAFT, OTHERS) }, ["capture.use", "capture.oversee"]);
    const list = await drafts("Czekają ponad 3 dni");
    expect(list.getByText("Ma dokończyć: Jan Próbny")).toBeVisible();
    expect(list.getByRole("button", { name: "Przekaż" })).toBeVisible();
    // Własny szkic jest tylko na głównej liście.
    expect(screen.getAllByText(DRAFT.text)).toHaveLength(1);
  });

  it("reszta o nie nawet nie pyta", async () => {
    const api = openDrafts();
    await drafts();
    expect(api.bodies(FORGOTTEN)).toEqual([]);
  });
});
