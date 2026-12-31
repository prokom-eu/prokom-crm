import type { Menu } from "@/features/menu/lib/screens";

/** Adres listy „Do uzupełnienia” w menu osoby. */
export const DRAFTS_PATH = "/szybko";

/** Menu zna i prawo, i włączony klocek, więc przycisk jest dokładnie wtedy, gdy zapis zadziała. */
export const canCapture = (menu: Menu | undefined) =>
  menu?.areas.some(({ items }) => items.some(({ path }) => path === DRAFTS_PATH)) ?? false;

/** Tyle przyjmuje serwer. Odmowa po godzinie w kolejce byłaby za późno. */
export const LARGEST_FILE = 20 * 1024 * 1024;

export interface Form {
  text: string;
  phone: string;
  waits_today: boolean;
  photos: File[];
}

export const EMPTY: Form = { text: "", phone: "", waits_today: false, photos: [] };

export const isEmpty = ({ text, phone, photos }: Form) =>
  !text.trim() && !phone.trim() && photos.length === 0;

/** Dopisuje, zamiast zastępować: nic, co ktoś wpisał, nie przepada. */
export const withText = (form: Form, text: string): Form => ({
  ...form,
  text: [form.text.trim(), text.trim()].filter(Boolean).join("\n"),
});
