import type { Process } from "@/features/cases/api";
import type { CardData } from "@/features/customers/api";
import { type Read, readMany } from "@/features/forms/lib/read";
import { ApiProblem } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";
import { momentToApi } from "@/shared/format";
import type { Line } from "@/shared/lines";

import type { Draft } from "../api";
import { texts } from "../texts";

type Schemas = components["schemas"];
export type Kind = keyof typeof texts.finish.kinds;
/** Komu to zapisać: rozpoznany klient (jego identyfikator) albo jedna z tych odpowiedzi. */
export const [NEW, FIND, LATER] = ["NEW", "FIND", "LATER"] as const;

export const LONGEST = { case: 200, task: 300 } as const;

/**
 * Pierwsza linia szkicu jako propozycja nazwy sprawy albo zadania. Cała, bo kropka częściej
 * kończy skrót („ul.”, „sp. z o.o.”) niż zdanie.
 */
export function titleOf({ text }: Pick<Draft, "text">, longest: number): string {
  const [line = ""] = text.trim().split("\n");
  return line.slice(0, longest).trim();
}

/** Zadanie i klient nie mają opisu, więc reszta tekstu zostaje tylko w zamkniętym szkicu. */
export function losesText({ text }: Pick<Draft, "text">, kind: Kind): boolean {
  if (kind === "CASE") return false;
  return kind === "CUSTOMER" ? text.trim() !== "" : titleOf({ text }, LONGEST.task) !== text.trim();
}

export const processName = ({ line, kind }: Process) => `${line} ${kind}`;

const wrong = (field: string, advice: string) =>
  new ApiProblem(400, { code: "invalid", errors: { [field]: [advice] } });

/** Z pól formularza robi to, w co szkic ma się zmienić. Brakujący wybór nazywa po imieniu. */
export function finishedOf(read: Read, { version }: Draft, processes: Process[]) {
  switch (read("kind") as Kind) {
    case "CUSTOMER":
      return { version, customer: customerOf(read, readMany<Line>(read, "lines")) };
    case "TASK":
      return { version, task: { ...taskOf(read), ...knownCustomer(read) } };
    case "CASE":
      return { version, case: caseOf(read, processes) };
  }
}

function caseOf(read: Read, processes: Process[]): Schemas["DraftAsCase"] {
  const process = processes.find((one) => processName(one) === read("process"));
  if (!process) throw wrong("process", texts.finish.noLine);
  const about =
    read("customer") === NEW
      ? { new_customer: customerOf(read, [process.line]) }
      : knownCustomer(read);
  return {
    line: process.line,
    kind: process.kind,
    title: read("title"),
    description: read("description"),
    ...about,
  };
}

const customerOf = (read: Read, lines: Line[]): Schemas["DraftAsCustomer"] => ({
  kind: read("customer_kind") as CardData["kind"],
  name: read("name"),
  lines,
  nip: read("nip"),
  first_name: read("first_name"),
  last_name: read("last_name"),
  phone: read("phone"),
  email: read("email"),
});

const taskOf = (read: Read) => ({
  title: read("title"),
  assignee_id: read("who"),
  due_at: momentToApi(read("until")),
});

function knownCustomer(read: Read): { customer_id?: string } {
  const chosen = read("customer");
  // why: numer telefonu mógł wskazać kogoś innego, więc wybór musi należeć do człowieka.
  if (!chosen) throw wrong("customer", texts.finish.noCustomer);
  if (chosen === LATER) return {};
  const id = chosen === FIND ? read("customer_id") : chosen;
  if (!id) throw wrong("customer_id", texts.finish.notFound);
  return { customer_id: id };
}
