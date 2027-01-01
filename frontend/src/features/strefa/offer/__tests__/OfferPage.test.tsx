import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { NoOffer } from "../components/NoOffer";
import { OfferPage } from "../components/OfferPage";
import type { Offer } from "../lib/answer";
import { line, offer, variant } from "./offer";

const show = (changes: Partial<Offer> = {}) => render(<OfferPage offer={offer(changes)} />);
const plain = (element: HTMLElement) => element.textContent.replaceAll("\u00a0", " ");

describe("oferta z linku", () => {
  it("mówi, co, za ile, do kiedy i do kogo zadzwonić", () => {
    const { container } = show();

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Oferta BIZ/2027/01/007");
    const text = plain(container);
    expect(text).toContain("Przygotowana dla: Pensjonat Zmyślony");
    expect(text).toContain("Oferta ważna do 31 stycznia 2027");
    expect(text).toContain("Razem z VAT246,00 zł");
    expect(text).toContain("VAT 23%46,00 zł");
    expect(screen.getByRole("link", { name: /Zadzwoń/ })).toHaveAttribute(
      "href",
      "tel:+48600000000",
    );
    expect(text).not.toContain("wersja");
    expect(text).not.toContain("nowszą");
  });

  it("nazywa cenę tak, jak ją liczy oferta, i mówi o rabacie", () => {
    show({ basis: "GROSS", variants: [variant({ lines: [line({ discount_percent: "7.5" })] })] });

    expect(screen.getByRole("columnheader", { name: "Cena brutto" })).toBeInTheDocument();
    expect(screen.getByText("po rabacie 7,5%")).toBeInTheDocument();
  });

  it("opis bez ceny nie ma pustych kwot", () => {
    const text = line({ name: "Uwaga", quantity: null, unit_price: null, value: null });
    show({ variants: [variant({ lines: [text] })] });

    const cells = within(screen.getByRole("table")).getAllByRole("cell");
    expect(plain(cells[0] ?? document.body)).toBe("CoUwaga");
    // Zostają same nazwy kolumn, które tabela wtedy chowa.
    expect(cells.slice(1).map(plain)).toEqual(["Ile", "Cena netto", "VAT", "Razem netto"]);
  });

  it("pokazuje wszystko, co napisał zespół", () => {
    const camera = line({
      description: "Widzi w nocy",
      parameters: [{ name: "Matryca", value: "4 Mpx" }],
    });
    const { container } = show({
      intro: "Dzień dobry",
      terms: "Płatność w 7 dni",
      cheaper_way: "Jedna kamera mniej",
      variants: [variant({ lines: [camera] })],
    });

    for (const written of [
      "Dzień dobry",
      "Widzi w nocy",
      "Matryca: 4 Mpx",
      "Tańsze wyjścieJedna kamera mniej",
      "WarunkiPłatność w 7 dni",
      "podaj numer oferty: BIZ/2027/01/007",
      "Ofertę przygotowujePaulina Próbna",
    ]) {
      expect(plain(container)).toContain(written);
    }
  });

  it("kwota i termin są przed pozycjami także dla czytnika ekranu", () => {
    show();

    const total = screen.getByRole("heading", { name: "Razem z VAT" });
    const isBefore = total.compareDocumentPosition(screen.getByRole("table"));
    expect(isBefore).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  });

  it("nie mówi, jak zamówić, gdy oferta tego nie ma albo klient już ją wziął", () => {
    const { rerender } = show({ has_how_to_order: false });
    expect(screen.queryByText("Jak zamówić")).not.toBeInTheDocument();

    rerender(<OfferPage offer={offer({ is_accepted: true })} />);

    expect(screen.queryByText("Jak zamówić")).not.toBeInTheDocument();
  });

  it("porównanie daje kwotę każdego wariantu", () => {
    show({
      layout: "COMPARISON",
      variants: [variant({ name: "Podstawa" }), variant({ name: "Spokój", gross: "492.00" })],
    });

    const choice = screen.getByRole("heading", { name: "Do wyboru, razem z VAT" }).parentElement;
    expect(plain(choice ?? document.body)).toContain("Podstawa246,00 złSpokój492,00 zł");
  });

  it("wariant bez nazwy dostaje numer, żeby było wiadomo, która to kwota", () => {
    show({ layout: "COMPARISON", variants: [variant(), variant({ gross: "492.00" })] });

    expect(screen.getByRole("table", { name: "Wariant 2" })).toBeInTheDocument();
    const choice = screen.getByRole("heading", { name: "Do wyboru, razem z VAT" }).parentElement;
    expect(plain(choice ?? document.body)).toContain("Wariant 1246,00 złWariant 2492,00 zł");
  });

  it("bez podsumowania nie pokazuje żadnej sumy", () => {
    const { container } = show({ has_summary: false });

    expect(plain(container)).not.toContain("246,00");
    expect(plain(container)).toContain("Oferta ważna do");
  });

  it("stara wersja mówi, że jest nowsza", () => {
    show({ version: 2, has_newer: true });

    expect(screen.getByText("wersja 2")).toBeInTheDocument();
    expect(screen.getByText(/nowszą wersję/)).toBeInTheDocument();
  });

  it("po przyjęciu dziękuje", () => {
    show({ is_accepted: true });

    expect(screen.getByText(/^Dziękujemy/)).toBeInTheDocument();
  });

  it.each([
    ["team", "data-palette", "forest"],
    ["business", "data-brand", "business"],
    ["client", "data-brand", "client"],
  ] as const)("linia %s ma swoje barwy", (brand, name, value) => {
    const { container } = show({ brand });

    expect(container.firstChild).toHaveAttribute(name, value);
  });
});

describe("link, który nie pokazuje oferty", () => {
  const expired = {
    kind: "expired",
    validUntil: "2027-01-31",
    phone: "600000000",
    hasNewer: false,
  } as const;

  it("po terminie mówi, do kiedy była ważna i do kogo zadzwonić", () => {
    const { container } = render(<NoOffer address="/oferta/abc" answer={expired} />);

    expect(plain(container)).toContain("Była ważna do 31 stycznia 2027");
    expect(screen.getByRole("link", { name: /600/ })).toHaveAttribute("href", "tel:+48600000000");
  });

  it("po odmowie nie podaje dnia, a o nowszej ofercie mówi", () => {
    const { container } = render(
      <NoOffer address="/oferta/abc" answer={{ ...expired, validUntil: null, hasNewer: true }} />,
    );

    expect(plain(container)).not.toContain("Była ważna");
    expect(plain(container)).toContain("nowszą wersję");
  });

  it.each(["unknown", "busy", "down"] as const)("%s też daje telefon do firmy", (kind) => {
    render(<NoOffer address="/oferta/abc" answer={{ kind }} />);

    expect(screen.getByRole("link", { name: /Zadzwoń/ })).toHaveAttribute(
      "href",
      "tel:+48883200151",
    );
  });

  it("przy awarii otwiera tę samą stronę od nowa", () => {
    render(<NoOffer address="/oferta/abc" answer={{ kind: "down" }} />);

    expect(screen.getByRole("link", { name: "Spróbuj ponownie" })).toHaveAttribute(
      "href",
      "/oferta/abc",
    );
  });
});
