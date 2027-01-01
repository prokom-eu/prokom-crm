import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";

import { fillNewCustomer, madeUpNip } from "../e2e/support/customer";
import { note, priced, sentOffer } from "../e2e/support/offer";
import { logIn, personWithPhone } from "../e2e/support/person";
import { shoot } from "./shoot";

const LINES = [
  priced("Kamera zewnętrzna 4 Mpx", "540.00", {
    quantity: "4",
    description: "Widzi w nocy do 30 m. Obudowa odporna na deszcz i mróz.",
  }),
  priced("Rejestrator na 8 kamer z dyskiem 4 TB", "1290.00", { discount_percent: "10" }),
  priced("Montaż i uruchomienie", "180.00", { kind: "SERVICE", unit: "godz.", quantity: "7.5" }),
  note("Kable prowadzimy w istniejących korytkach."),
];

test("oferta z linku", async ({ page }) => {
  test.slow();
  await logIn(page.request, await personWithPhone({ role: "OWNER" }));
  const customer = `Pensjonat Zmyślony ${randomUUID().slice(0, 4)}`;
  await fillNewCustomer(page, customer, madeUpNip());
  await page.getByRole("button", { name: "Dodaj klienta" }).click();
  await expect(page.getByRole("heading", { name: customer, level: 1 })).toBeVisible();
  const customerId = new URL(page.url()).pathname.split("/").at(-1) ?? "";
  const words = {
    intro: "Dzień dobry, tak jak rozmawialiśmy: cztery kamery na parking i wejście.",
    terms: "Termin: 2 tygodnie od zamówienia.\nGwarancja: 24 miesiące na sprzęt i montaż.",
  };

  await page.goto(
    await sentOffer(page.request, {
      customerId,
      content: { ...words, variants: [{ name: "", lines: LINES }] },
    }),
  );
  await shoot(page, "oferta-link");

  await page.goto(
    await sentOffer(page.request, {
      line: "SKLEPY",
      content: {
        ...words,
        layout: "COMPARISON",
        basis: "GROSS",
        variants: [
          { name: "Podstawa", lines: LINES.slice(0, 2) },
          { name: "Spokój", lines: LINES },
        ],
      },
    }),
  );
  await shoot(page, "oferta-link-porownanie");

  await page.goto(`/oferta/${"a".repeat(43)}`);
  await shoot(page, "oferta-link-zly");
});
