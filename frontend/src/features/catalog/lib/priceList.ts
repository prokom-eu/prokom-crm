import type { Line, Service } from "../api";

export const LINES: Record<Line, string> = {
  BIZNES: "Biznes",
  INSTALACJE: "Instalacje",
  SOFTWARE: "Software",
  SKLEPY: "Sklepy",
};
export const EVERY_LINE = "";
export type LineChoice = Line | typeof EVERY_LINE;

export function lineChoices(everyLine: string): { value: LineChoice; label: string }[] {
  const lines = Object.entries(LINES) as [Line, string][];
  return [
    { value: EVERY_LINE, label: everyLine },
    ...lines.map(([value, label]) => ({ value, label })),
  ];
}

/** Usługi linii razem z tymi, które ma każda linia, np. dojazd. */
export const inLine = (services: Service[], line: LineChoice) =>
  line === EVERY_LINE
    ? services
    : services.filter((service) => service.line === null || service.line === line);

/** „45 min”, „1,5 godz.”, „1 godz. 20 min”. */
export function formatMinutes(minutes: number): string {
  if (minutes < 60) return `${String(minutes)} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (rest === 0) return `${String(hours)} godz.`;
  if (rest === 30) return `${String(hours)},5 godz.`;
  return `${String(hours)} godz. ${String(rest)} min`;
}

/** Kwota tak, jak pisze ją człowiek („1 250,50”), w zapisie API. Czy ma sens, mówi serwer. */
export const amountToApi = (typed: string) => typed.replaceAll(/\s|zł/g, "").replace(",", ".");
export const amountToField = (amount: string) => amount.replace(".", ",");
