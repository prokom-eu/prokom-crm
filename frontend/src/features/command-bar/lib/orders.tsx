import { Calculator, Clock, ListChecks, Phone } from "lucide-react";

import { formatMoney, formatPhone, formatWhen } from "@/shared/format";

import type { Proposal } from "../api";
import { texts } from "../texts";
import type { Entry } from "./find";

const { orders } = texts;
const LOOK = { "aria-hidden": true, className: "size-5" } as const;

export interface Doing {
  /** Prawo do zadań. Bez niego „zadzwoń jutro” otwiera kartę klienta. */
  canAdd: boolean;
  /** Od razu zapisuje. Daje się cofnąć. */
  add: (proposal: Proposal) => void;
  /** Otwiera okno, w którym człowiek uzupełnia albo poprawia. */
  check: (proposal: Proposal) => void;
  call: (customerId: string, number: string) => void;
  openCustomer: (id: string) => void;
  copy: (amount: string) => void;
}

const joined = (parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(", ");

/** O kogo chodzi: osoba, a bez niej firma. */
const whoIn = ({ person, customer }: Proposal) => person || (customer?.name ?? "");

/** Minionego terminu serwer nie przyjmie, a niepewne musi najpierw zobaczyć człowiek. */
export const isReady = ({ needs, warning }: Proposal) =>
  needs.length === 0 && warning !== "past" && warning !== "unsure";

/** Zadanie potrzebuje tytułu, także gdy zdanie mówi tylko, o kogo chodzi. */
export const titleOf = (proposal: Proposal) => {
  const who = whoIn(proposal);
  return proposal.text || (who && orders.contact(who));
};

/** Zdanie rozpoznane przez serwer jako pozycje paska. Rodzaj, którego nie znamy, pomijamy. */
export function ordersOf(proposals: Proposal[], text: string, doing: Doing): Entry[] {
  return proposals.flatMap((given) => {
    const proposal = given.kind === "call" && given.at && doing.canAdd ? callLater(given) : given;
    const { kind } = proposal;
    // why: treść, a nie numer. Pod wybraną propozycją nie może się znaleźć inny klient.
    const id = JSON.stringify(given);
    if (kind === "amount") return amountOf(proposal, id, text, doing);
    if (kind === "call") return callOf(proposal, id, doing);
    if (kind === "reminder" || kind === "task") return { ...taskOf(proposal, doing), id };
    return [];
  });
}

/** „Zadzwoń do Anny jutro o 9” to przypomnienie, a nie telefon teraz. */
const callLater = (proposal: Proposal): Proposal => ({
  ...proposal,
  kind: "reminder",
  text: joined([orders.callLater(whoIn(proposal)), proposal.text]),
  needs: [],
});

function taskOf(proposal: Proposal, doing: Doing): Omit<Entry, "id"> {
  const { kind, text, customer, person, assignee, at, warning, needs } = proposal;
  const isReminder = kind === "reminder";
  const canAdd = isReady(proposal);
  const what = text || whoIn(proposal) || orders.noText;
  return {
    group: "todo",
    label: isReminder ? orders.reminder(what) : orders.task(what),
    detail: joined([
      at ? formatWhen(at) : orders.noTime,
      text && person,
      (text || person) && customer?.name,
      assignee && orders.somebodys(assignee.name),
      needs.includes("assignee") && orders.noPerson,
      warning && orders.warnings[warning],
    ]),
    icon: isReminder ? <Clock {...LOOK} /> : <ListChecks {...LOOK} />,
    verb: canAdd ? orders.do : orders.check,
    run: () => {
      (canAdd ? doing.add : doing.check)(proposal);
    },
  };
}

function callOf(proposal: Proposal, id: string, doing: Doing): Entry[] {
  const { customer, person, number, warning } = proposal;
  if (!customer) return [];
  const canCall = isReady(proposal) && !proposal.at;
  return [
    {
      id,
      group: "todo",
      label: orders.call(person || customer.name),
      detail: joined([
        person && customer.name,
        number ? formatPhone(number) : orders.noNumber,
        warning && orders.warnings[warning],
      ]),
      icon: <Phone {...LOOK} />,
      verb: canCall ? orders.dial : texts.go,
      run: () => {
        if (canCall) doing.call(customer.id, number);
        else doing.openCustomer(customer.id);
      },
    },
  ];
}

function amountOf({ amount }: Proposal, id: string, text: string, doing: Doing): Entry[] {
  if (!amount) return [];
  // Skopiuje tę kwotę, której ktoś jeszcze nie zna.
  const wanted = text.toLowerCase().includes("brutto") ? amount.net : amount.gross;
  return [
    {
      id,
      group: "answer",
      label: orders.amount(formatMoney(amount.net), formatMoney(amount.gross)),
      detail: orders.vat(formatMoney(amount.vat)),
      icon: <Calculator {...LOOK} />,
      verb: orders.copy,
      run: () => {
        doing.copy(wanted.replace(".", ","));
      },
    },
  ];
}
