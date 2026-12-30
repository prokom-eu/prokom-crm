import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";

import { CAMERA, openPriceList, TRAVEL } from "./openPriceList";

const CHANGE = "PUT catalog/services/s1";
const RATES = "POST catalog/services/s1/rates";
const theirs = { ...TRAVEL, version: 4, name: "Dojazd kolegi", vat_rate: "23" };
const press = async (name: string) => {
  fireEvent.click(await screen.findByRole("button", { name }));
  return within(await screen.findByRole("dialog"));
};
const NEW_RATE = "Nowa stawka: Dojazd do klienta";

describe("okno z formularzem", () => {
  it("nie zapisuje starego tekstu na cudzej zmianie, dopóki ktoś jej nie wczyta", async () => {
    const conflict = refuse(409, "catalog_changed", { title: "Ktoś to właśnie zmienił." });
    const api = openPriceList([TRAVEL], {
      "GET catalog/services": [
        { services: [TRAVEL] },
        { services: [theirs] },
        { services: [theirs] },
        { services: [theirs] },
      ],
      [CHANGE]: [conflict, conflict, done],
    });
    const dialog = await press("Popraw opis: Dojazd do klienta");
    fireEvent.change(dialog.getByLabelText("Nazwa"), { target: { value: "Mój dojazd" } });
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));
    const reload = await dialog.findByRole("button", { name: "Wczytaj aktualne dane" });
    expect(dialog.getByLabelText("Nazwa")).toHaveValue("Mój dojazd");

    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));
    await waitFor(() => {
      expect(api.bodies(CHANGE)).toHaveLength(2);
    });
    fireEvent.click(await dialog.findByRole("button", { name: "Wczytaj aktualne dane" }));
    expect(reload).not.toBeInTheDocument();
    expect(dialog.getByLabelText("Nazwa")).toHaveValue("Dojazd kolegi");
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await screen.findByText("Opis zapisany");
    expect(api.bodies(CHANGE)).toMatchObject([
      { version: 3, service: { name: "Mój dojazd", vat_rate: "8" } },
      { version: 3, service: { name: "Mój dojazd", vat_rate: "8" } },
      { version: 4, service: { name: "Dojazd kolegi", vat_rate: "23" } },
    ]);
  });

  it("ta sama stawka ustalona drugi raz to nowa czynność", async () => {
    const api = openPriceList([TRAVEL], { [RATES]: { id: "r" } });

    for (const times of [1, 2]) {
      const dialog = await press(NEW_RATE);
      fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));
      await waitFor(() => {
        expect(api.keys(RATES)).toHaveLength(times);
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    }

    expect(new Set(api.keys(RATES)).size).toBe(2);
  });

  it("nie zamyka się w trakcie zapisu, więc kłopot nie ginie", async () => {
    let fail = () => {};
    const slowly = () =>
      new Promise<Response>((resolve) => {
        fail = () => {
          resolve(refuse(500, "error")());
        };
      });
    openPriceList([TRAVEL], { [RATES]: slowly });
    const dialog = await press(NEW_RATE);

    fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));
    await dialog.findByRole("button", { name: "Ustal stawkę", busy: true });
    fireEvent.click(dialog.getByRole("button", { name: "Zamknij" }));
    fail();

    expect(await dialog.findByRole("alert")).toBeVisible();
    fireEvent.click(dialog.getByRole("button", { name: "Zamknij" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("przy stawce z przyszłą datą mówi, od kiedy obowiązuje", async () => {
    openPriceList([TRAVEL], { [RATES]: { id: "r" } });
    const dialog = await press(NEW_RATE);

    fireEvent.change(dialog.getByLabelText("Obowiązuje od"), { target: { value: "2099-01-05" } });
    fireEvent.click(dialog.getByRole("button", { name: "Ustal stawkę" }));

    expect(await screen.findByText("Nowa stawka obowiązuje od pon 05.01.2099")).toBeInTheDocument();
  });

  it("po zmianie linii usługa nie znika za filtrem", async () => {
    const moved = { ...CAMERA, line: "SKLEPY" };
    openPriceList([], {
      "GET catalog/services": [{ services: [CAMERA] }, { services: [moved] }],
      "PUT catalog/services/s2": done,
    });
    fireEvent.click(await screen.findByRole("radio", { name: "Instalacje" }));
    const dialog = await press("Popraw opis: Montaż kamery");
    fireEvent.click(dialog.getByRole("radio", { name: "Sklepy" }));
    fireEvent.click(dialog.getByRole("button", { name: "Zapisz" }));

    await screen.findByText("Opis zapisany");
    expect(await screen.findByRole("row", { name: /Montaż kamery.*Sklepy/ })).toBeVisible();
    expect(screen.getByRole("radio", { name: "Wszystkie" })).toBeChecked();
  });
});

it("brak prawa wygląda jak zły adres, a nie jak awaria", async () => {
  openPriceList([], {
    permissions: [],
    "GET catalog/services": refuse(403, "access_denied"),
    "GET catalog/bundles": refuse(403, "access_denied"),
  });

  expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  expect(screen.queryByText("Zestawy")).not.toBeInTheDocument();
});
