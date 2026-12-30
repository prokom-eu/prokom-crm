import { fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactNode } from "react";

import { Providers } from "@/app/providers";
import { fakeApi } from "@/features/auth/__tests__/fakeApi";
import { ME } from "@/features/shell/__tests__/openShell";

export const CAMERA = {
  id: "p1",
  version: 2,
  name: "Kamera zewnętrzna",
  brand: "Zmyślona",
  maker_symbol: "KZ-4",
  ean: "5901234123457",
  ean_is_valid: true,
  category: "Monitoring",
  unit: "szt.",
  vat_rate: "23",
  parameters: [{ name: "Rozdzielczość", value: "4 Mpx" }],
};
export const TILL = { ...CAMERA, id: "p2", name: "Kasa fiskalna", ean: "123", ean_is_valid: false };
export const PRICES = [
  {
    id: "c2",
    net: "170.00",
    currency: "EUR",
    supplier: "",
    source: "MANUAL",
    valid_from: "2099-01-05",
    valid_to: null,
  },
  {
    id: "c1",
    net: "165.00",
    currency: "PLN",
    supplier: "Hurtownia Próbna",
    source: "INVOICE",
    valid_from: "2026-12-01",
    valid_to: null,
  },
];
export const SELLER = ["catalog.view", "catalog.edit", "catalog.view_cost"];
type Answers = Parameters<typeof fakeApi>[0];

export function open(element: ReactNode, answers: Answers, permissions = SELLER) {
  const api = fakeApi({ "GET auth/me": { ...ME, permissions }, ...answers });
  render(<Providers>{element}</Providers>);
  return api;
}
export const button = async (name: string) => screen.findByRole("button", { name });
export const press = async (name: string) => {
  fireEvent.click(await button(name));
  return within(await screen.findByRole("dialog"));
};
export const fill = (label: string, value: string) => {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
};
