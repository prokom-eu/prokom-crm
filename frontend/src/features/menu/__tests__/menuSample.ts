import type { Menu } from "../lib/screens";

export const MENU: Menu = {
  areas: [
    {
      code: "today",
      name: "Dziś",
      items: [
        { module: "today", label: "Przegląd dnia", path: "/dzis" },
        { module: "cases", label: "Sprawy", path: "/sprawy" },
      ],
    },
    {
      code: "sales",
      name: "Sprzedaż",
      items: [
        { module: "customers", label: "Klienci", path: "/klienci" },
        { module: "offers", label: "Oferty", path: "/oferty" },
      ],
    },
  ],
};
