/**
 * Pokazywanie liczb i dat po polsku. Tu się nic nie liczy: kwoty przychodzą z API jako tekst
 * dziesiętny i tylko dostają odstępy i walutę.
 */
const COMPANY_ZONE = "Europe/Warsaw";

const moneyIn = (currency: string) =>
  new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency,
    // why: polskie ustawienia domyślne piszą 1849,00 bez odstępu.
    useGrouping: "always",
  });
const zloty = moneyIn("PLN");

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
export function formatMoney(amount: string, currency = "PLN"): string {
  // why: Intl czyta tekst dziesiętny dokładnie, ale typy TypeScript dopuszczają tylko wzór liczby.
  return (currency === "PLN" ? zloty : moneyIn(currency)).format(amount as `${number}`);
}

const POLISH_NUMBER = /^\+48(\d{3})(\d{3})(\d{3})$/;

/** „600 000 000”. Numer z zagranicy zostaje z kierunkowym. */
export const formatPhone = (phone: string) =>
  // why: twarde spacje, żeby numer nie łamał się w połowie.
  phone.replace(POLISH_NUMBER, "$1\u00a0$2\u00a0$3");

/** „pt 09.10.2026”, według zegara firmy. */
export function formatDate(moment: string): string {
  const parts = date.formatToParts(new Date(moment));
  const part = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((found) => found.type === type)?.value ?? "";
  const weekday = part("weekday").replace(".", "");
  return `${weekday} ${part("day")}.${part("month")}.${part("year")}`;
}

/** Dzisiejszy dzień firmy w zapisie API i pola daty: „2026-10-09”. */
export function companyToday(): string {
  // why: szwedzki zapis daty to dokładnie rok-miesiąc-dzień.
  return new Intl.DateTimeFormat("sv-SE", { timeZone: COMPANY_ZONE }).format(new Date());
}

/** „09:05”, według zegara firmy. */
export function formatTime(moment: string): string {
  return time.format(new Date(moment));
}
