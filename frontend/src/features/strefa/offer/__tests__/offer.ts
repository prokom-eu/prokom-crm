import type { Line, Offer, Variant } from "../lib/answer";

export const line = (changes: Partial<Line> = {}): Line => ({
  name: "Kamera ćwiczebna",
  description: "",
  parameters: [],
  unit: "szt.",
  vat_rate: "23",
  quantity: "2",
  unit_price: "100.00",
  discount_percent: "0",
  value: "200.00",
  ...changes,
});

export const variant = (changes: Partial<Variant> = {}): Variant => ({
  name: "",
  lines: [line()],
  net: "200.00",
  vat: "46.00",
  gross: "246.00",
  by_rate: [{ vat_rate: "23", net: "200.00", vat: "46.00", gross: "246.00" }],
  ...changes,
});

/** Zmyślona oferta, taka, jaką oddaje publiczne API. */
export const offer = (changes: Partial<Offer> = {}): Offer => ({
  number: "BIZ/2027/01/007",
  version: 1,
  has_newer: false,
  is_accepted: false,
  brand: "business",
  layout: "SET",
  basis: "NET",
  valid_until: "2027-01-31",
  intro: "",
  terms: "",
  cheaper_way: "",
  buyer_name: "Pensjonat Zmyślony",
  issuer_name: "Paulina Próbna",
  has_summary: true,
  has_how_to_order: true,
  variants: [variant()],
  company: { name: "Firma Zmyślona", phone: "600 000 000", email: "biuro@example.test" },
  ...changes,
});
