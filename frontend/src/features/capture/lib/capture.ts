import { texts } from "../texts";
import type { Menu } from "@/features/menu/lib/screens";

/** Adres listy „Do uzupełnienia” w menu osoby. */
export const DRAFTS_PATH = "/szybko";

/** Menu zna i prawo, i włączony klocek, więc przycisk jest dokładnie wtedy, gdy zapis zadziała. */
export const canCapture = (menu: Menu | undefined) =>
  menu?.areas.some(({ items }) => items.some(({ path }) => path === DRAFTS_PATH)) ?? false;

/** Tyle przyjmuje serwer. Odmowa po godzinie w kolejce byłaby za późno. */
export const LARGEST_FILE = 20 * 1024 * 1024;

/** Dopisany tekst z paska omija limit pola, a zapisu odrzuconego przez serwer nie da się skrócić. */
export const LONGEST_TEXT = 5000;

/** To, co przyjmuje serwer (`core/files/domain/media.py`). */
const ENDINGS = [".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".pdf"];

export interface Form {
  text: string;
  phone: string;
  waits_today: boolean;
  photos: File[];
}

export const EMPTY: Form = { text: "", phone: "", waits_today: false, photos: [] };

const isEmpty = ({ text, phone, photos }: Form) =>
  !text.trim() && !phone.trim() && photos.length === 0;

/** Co poprawić, zanim zapis trafi do kolejki. */
export function problemOf(form: Form): string | undefined {
  if (isEmpty(form)) return texts.nothing;
  return form.text.length > LONGEST_TEXT ? texts.tooLong : undefined;
}

/** Dlaczego tego pliku nie da się dodać. */
export function problemOfFile({ name, size }: File): string | undefined {
  if (!ENDINGS.some((ending) => name.toLowerCase().endsWith(ending))) return texts.wrongFile(name);
  return size > LARGEST_FILE ? texts.tooLarge(name) : undefined;
}

/** Dopisuje, zamiast zastępować: nic, co ktoś wpisał, nie przepada. */
export const withText = (form: Form, text: string): Form => ({
  ...form,
  text: [form.text.trim(), text.trim()].filter(Boolean).join("\n"),
});
