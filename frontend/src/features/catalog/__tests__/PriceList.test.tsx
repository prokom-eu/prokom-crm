import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";

import { CAMERA, openPriceList, OWNER, TRAVEL } from "./openPriceList";

const TRANSFER = { ...TRAVEL, id: "s3", name: "Przeniesienie danych", line: "SKLEPY" };
const row = async (name: RegExp) => screen.findByRole("row", { name });

describe("cennik usług", () => {
  it("pokazuje cenę, koszt, czas i linię słowami", async () => {
    openPriceList([TRAVEL, CAMERA]);

    const travel = await row(/Dojazd/);
    expect(travel).toHaveTextContent(
      /Rabka i okolice.*wyjazd.*60,00\szł.*24,00\szł.*30 min.*wszystkie/,
    );
    expect(await row(/Montaż/)).toHaveTextContent(/1\s290,50\szł.*1,5 godz\..*Instalacje/);
  });

  it("osobie bez prawa do kosztów nie wspomina o nich i nie daje przycisków", async () => {
    openPriceList([{ ...TRAVEL, cost_net: undefined }], { permissions: ["catalog.view"] });

    await row(/Dojazd/);
    expect(screen.queryByText(/koszt/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("linia zostawia swoje usługi i te dla wszystkich linii", async () => {
    openPriceList([TRAVEL, CAMERA, TRANSFER]);

    fireEvent.click(await screen.findByRole("radio", { name: "Sklepy" }));

    expect(screen.getAllByRole("row")).toHaveLength(3);
    expect(screen.queryByText("Montaż kamery")).not.toBeInTheDocument();
  });

  it("linia bez usług mówi, że nic w niej nie ma", async () => {
    openPriceList([CAMERA]);

    fireEvent.click(await screen.findByRole("radio", { name: "Software" }));

    expect(screen.getByText("W tej linii nie ma jeszcze usług.")).toBeVisible();
  });

  it("mówi, które stawki są przykładowe", async () => {
    openPriceList([TRAVEL, { ...CAMERA, is_example: true }]);

    expect(await screen.findByText("Część stawek jest przykładowa")).toBeVisible();
    expect(await row(/Montaż/)).toHaveTextContent("przykładowa");
    expect(await row(/Dojazd/)).not.toHaveTextContent("przykładowa");
  });

  it("gdy przykładowe są wszystkie, mówi to raz", async () => {
    openPriceList([{ ...TRAVEL, is_example: true }]);

    expect(await screen.findByText("Stawki są przykładowe")).toBeVisible();
    expect(await row(/Dojazd/)).not.toHaveTextContent("przykładowa");
  });

  it("pokazuje zestawy z ich składem", async () => {
    const items = [{ name: "Kasa" }, { name: "Fiskalizacja" }];
    openPriceList([TRAVEL], {
      "GET catalog/bundles": { bundles: [{ id: "b", name: "Na start", items }] },
    });

    expect(await screen.findByText("Kasa, Fiskalizacja")).toBeVisible();
  });

  it.each([
    [OWNER, /Dodaj pierwszą usługę/],
    [["catalog.view"], /dodaje właściciel systemu/],
  ])("pusty cennik mówi, co dalej", async (permissions, text) => {
    openPriceList([], { permissions });

    expect(await screen.findByText(text)).toBeVisible();
  });

  it("po kłopocie pozwala wczytać jeszcze raz", async () => {
    openPriceList([], { "GET catalog/services": [refuse(400, "error"), { services: [TRAVEL] }] });

    fireEvent.click(await screen.findByRole("button", { name: "Wczytaj jeszcze raz" }));

    expect(await row(/Dojazd/)).toBeVisible();
  });
});
