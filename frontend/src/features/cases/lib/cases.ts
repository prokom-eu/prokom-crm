import { type Line, LINES } from "@/shared/lines";

import type { CaseRow, CaseSearch, CaseState, Process, SavedView, Stage } from "../api";
import { texts } from "../texts";
import { type Due, dueAt } from "./due";

export interface Filters {
  view: keyof typeof texts.views;
  line: Line | "ALL";
  whose: keyof typeof texts.whose;
  state: CaseState;
}
export const NO_FILTERS: Filters = { view: "board", line: "ALL", whose: "ALL", state: "OPEN" };

const PARAMS = {
  view: { name: "widok", known: texts.views },
  line: { name: "linia", known: LINES },
  whose: { name: "czyje", known: texts.whose },
  state: { name: "stan", known: texts.states },
} as const;
const FIELDS = Object.keys(PARAMS) as (keyof Filters)[];

/** Filtry są w adresie, więc wracają po „Wstecz”. Szukanego tekstu tam nie ma: może być nazwiskiem. */
export function addressOf(filters: Filters): string {
  const params = new URLSearchParams();
  for (const field of FIELDS)
    if (filters[field] !== NO_FILTERS[field]) params.set(PARAMS[field].name, filters[field]);
  return params.size ? `/sprawy?${params.toString()}` : "/sprawy";
}

export function filtersFrom(params: Pick<URLSearchParams, "get">): Filters {
  const known = FIELDS.flatMap((field) => {
    const value = params.get(PARAMS[field].name);
    return value && Object.hasOwn(PARAMS[field].known, value) ? [[field, value]] : [];
  });
  return { ...NO_FILTERS, ...(Object.fromEntries(known) as Partial<Filters>) };
}

/** Zapisany widok jako filtry ekranu i odwrotnie. Szukanego tekstu nie zapisujemy, jak w adresie. */
export const filtersOfView = ({ layout, line, whose, state }: SavedView): Filters => ({
  view: layout,
  line: line ?? "ALL",
  whose,
  state,
});
export const viewOf = ({ view, line, whose, state }: Filters) => ({
  layout: view,
  line: line === "ALL" ? null : line,
  whose,
  state,
});

export function searchOf({ line, whose, state }: Filters, text: string, me: string): CaseSearch {
  return {
    ...(state !== "OPEN" && { state }),
    ...(line !== "ALL" && { line }),
    ...(whose === "MINE" && { owner_id: me }),
    ...(whose === "FREE" && { only_to_take: true }),
    ...(text && { text }),
  };
}

export interface Column extends Stage {
  rows: CaseRow[];
}
export interface Board extends Process {
  columns: Column[];
}

/** Osobna tablica na każdy proces, bo linie mają różne etapy. */
export const boardsOf = (processes: Process[], rows: CaseRow[]): Board[] =>
  processes
    .map((process) => ({
      ...process,
      columns: process.stages.map((stage) => ({
        ...stage,
        rows: rows.filter(({ stage_id }) => stage_id === stage.id),
      })),
    }))
    .filter(({ columns }) => columns.some((column) => column.rows.length > 0));

/** Co na sprawie widać od razu: termin albo to, jak się skończyła. */
export function dueOf(row: CaseRow, now = new Date()): Due {
  if (row.state !== "OPEN")
    return { tone: row.state === "WON" ? "ok" : "neutral", text: texts.outcome[row.state] };
  const due = dueAt(row.next_step_at ?? row.answer_by, now);
  const isAnswer = !row.owner_id && due.tone !== "danger";
  return isAnswer ? { ...due, text: texts.answerBy(due.text) } : due;
}

/** Do kogo należy sprawa na pierwszy rzut oka: klient, a bez niego sam temat. */
export const nameOf = ({ customer, title }: Pick<CaseRow, "customer" | "title">) =>
  customer?.name ?? title;

export const caseAddress = (id: string) => `/sprawy/${id}`;
