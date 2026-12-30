import type { StatusBadge } from "@/shared/ui/StatusBadge";
import { formatWhen } from "@/shared/format";
import { type Line, LINES } from "@/shared/lines";

import type { CaseRow, CaseSearch, CaseState, Process, Stage } from "../api";
import { texts } from "../texts";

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

type Tone = Parameters<typeof StatusBadge>[0]["tone"];

/** Co na sprawie widać od razu: termin albo to, jak się skończyła. */
export function dueOf(row: CaseRow, now = new Date()): { tone: Tone; text: string } {
  if (row.state !== "OPEN")
    return { tone: row.state === "WON" ? "ok" : "neutral", text: texts.outcome[row.state] };
  const at = row.next_step_at ?? row.answer_by;
  const when = formatWhen(at, now);
  if (Date.parse(at) <= now.getTime()) return { tone: "danger", text: texts.late(when) };
  const isToday = when.startsWith("dziś");
  return { tone: isToday ? "warn" : "neutral", text: row.owner_id ? when : texts.answerBy(when) };
}

/** Do kogo należy sprawa na pierwszy rzut oka: klient, a bez niego sam temat. */
export const nameOf = ({ customer, title }: CaseRow) => customer?.name ?? title;
