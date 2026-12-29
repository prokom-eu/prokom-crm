import type { components } from "./api/schema";

export type Line = components["schemas"]["BusinessLine"];

/** Linie firmy tak, jak nazywa je zespół. */
export const LINES: Record<Line, string> = {
  BIZNES: "Biznes",
  INSTALACJE: "Instalacje",
  SOFTWARE: "Software",
  SKLEPY: "Sklepy",
};
