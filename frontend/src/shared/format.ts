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

const day = new Intl.DateTimeFormat("pl-PL", {
  // why: sam dzień nie ma godziny, więc strefa firmy mogłaby go tylko przesunąć.
  timeZone: "UTC",
  day: "numeric",
  month: "long",
  year: "numeric",
});

/** „15 stycznia 2027” z samego dnia: „2027-01-15”. */
export const formatDay = (date: string) => day.format(Date.parse(date)).replaceAll(" ", "\u00a0");

const quantity = new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 3 });

/** „2,5”, bez zer na końcu. */
export const formatQuantity = (amount: string) => quantity.format(amount as `${number}`);

/** Adres do wybrania numeru, także zapisanego z odstępami. */
export function phoneLink(phone: string): string {
  const number = phone.replaceAll(/[^\d+]/g, "");
  return `tel:${/^\d{9}$/.test(number) ? `+48${number}` : number}`;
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
export const companyToday = () => companyDay(new Date());

export function companyDay(moment: Date): string {
  // why: szwedzki zapis daty to dokładnie rok-miesiąc-dzień.
  return new Intl.DateTimeFormat("sv-SE", { timeZone: COMPANY_ZONE }).format(moment);
}

const NEAR_DAYS = ["wczoraj", "dziś", "jutro"];

/** „dziś 12:00”, „jutro 09:00”, „pt 08.01 09:00”. Nie łamie się w środku. */
export function formatWhen(moment: string, now = new Date()): string {
  const [day, today] = [companyDay(new Date(moment)), companyDay(now)];
  // why: liczone od samych dni, bo doba ze zmianą czasu ma 23 albo 25 godzin.
  const distance = (Date.parse(day) - Date.parse(today)) / 86_400_000;
  // Bez roku, dopóki wiadomo, o który chodzi: w grudniu styczeń to ten najbliższy.
  const isNear = Math.abs(distance) < 183;
  const date = isNear ? formatDate(moment).slice(0, -".2027".length) : formatDate(moment);
  return `${NEAR_DAYS[distance + 1] ?? date} ${formatTime(moment)}`.replaceAll(" ", "\u00a0");
}

/** Chwila w zapisie pola `datetime-local`: „2027-01-08T10:00” na zegarze firmy. */
export const momentToField = (moment: string) =>
  `${companyDay(new Date(moment))}T${formatTime(moment)}`;

/** Odwrotnie: to, co wpisano na zegarze firmy, jako chwila dla API. */
export function momentToApi(typed: string): string {
  // Puste pole i literówka w roku, np. 20277: serwer powie, co poprawić.
  if (!/^[12]\d{3}-/.test(typed)) return typed;
  const wanted = Date.parse(`${typed}Z`);
  const shownAt = (at: number) => Date.parse(`${momentToField(new Date(at).toISOString())}Z`);
  // why: drugi krok poprawia wynik w dniu zmiany czasu, gdy pierwszy trafił w stare przesunięcie.
  const near = wanted - (shownAt(wanted) - wanted);
  return new Date(near - (shownAt(near) - wanted)).toISOString();
}

/** „09:05”, według zegara firmy. */
export function formatTime(moment: string): string {
  return time.format(new Date(moment));
}
