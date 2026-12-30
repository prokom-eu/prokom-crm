import type { PurchasePrice } from "../api";

export const SOURCES: Record<PurchasePrice["source"], string> = {
  MANUAL: "wpisana ręcznie",
  INVOICE: "faktura",
  KSEF: "KSeF",
  PRICE_LIST: "cennik hurtowni",
};

const VAT: Record<string, string> = { zw: "zwolniona", np: "nie podlega" };
export const VAT_CODES = ["23", "8", "5", "0", "zw", "np"];
export const vatLabel = (code: string) => VAT[code] ?? `${code}%`;

export const productAddress = (id: string) => `/katalog/${id}`;
