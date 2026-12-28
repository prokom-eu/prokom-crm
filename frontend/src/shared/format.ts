/**
 * Pokazywanie liczb i dat po polsku. Tu się nic nie liczy: kwoty przychodzą z API jako tekst
 * dziesiętny i tylko dostają odstępy i walutę.
 */
const COMPANY_ZONE = "Europe/Warsaw";

const money = new Intl.NumberFormat("pl-PL", {
  style: "currency",
  currency: "PLN",
  // why: polskie ustawienia domyślne piszą 1849,00 bez odstępu.
  useGrouping: "always",
});

const date = new Intl.DateTimeFormat("pl-PL", {
  timeZone: COMPANY_ZONE,
  weekday: "short",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});

const time = new Intl.DateTimeFormat("pl-PL", {
  timeZone: COMPANY_ZONE,
  hour: "2-digit",
  minute: "2-digit",
});

/** „1 849,00 zł”. Tekst zamiast liczby, bo liczba zaokrągliłaby duże kwoty. */
export function formatMoney(amount: string): string {
  // why: Intl czyta tekst dziesiętny dokładnie, ale typy TypeScript dopuszczają tylko wzór liczby.
  return money.format(amount as `${number}`);
}

/** „pt 09.10.2026”, według zegara firmy. */
export function formatDate(moment: string): string {
  const parts = date.formatToParts(new Date(moment));
  const part = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((found) => found.type === type)?.value ?? "";
  const weekday = part("weekday").replace(".", "");
  return `${weekday} ${part("day")}.${part("month")}.${part("year")}`;
}

/** „09:05”, według zegara firmy. */
export function formatTime(moment: string): string {
  return time.format(new Date(moment));
}
