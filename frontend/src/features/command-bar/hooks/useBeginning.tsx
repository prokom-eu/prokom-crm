import { useQuery } from "@tanstack/react-query";
import { Calculator, Clock, ListChecks, Phone, Sun } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { CUSTOMERS_EDIT } from "@/features/customers/permissions";
import { TASKS_EDIT } from "@/features/tasks/permissions";
import { fetchDay } from "@/features/today/api";
import { addressOf, customerOf, leftOf, reasonOf } from "@/features/today/lib/day";
import { TODAY_VIEW } from "@/features/today/permissions";
import { queryKeys } from "@/shared/api/queryKeys";

import type { Entry } from "../lib/find";
import { texts } from "../texts";

const LOOK = { "aria-hidden": true, className: "size-5" } as const;
const EXAMPLES = [
  { text: "przypomnij serwis kasy jutro o 9", icon: <Clock {...LOOK} />, right: TASKS_EDIT },
  { text: "zadanie wymienić rolki w środę", icon: <ListChecks {...LOOK} />, right: TASKS_EDIT },
  { text: "zadzwoń do Anny", icon: <Phone {...LOOK} />, right: CUSTOMERS_EDIT },
  { text: "1200 netto", icon: <Calculator {...LOOK} />, right: "" },
];

interface Asked {
  isOpen: boolean;
  go: (address: string) => void;
  write: (text: string) => void;
}

/** Pusty pasek: jedna rzecz do zrobienia teraz i przykłady zdań (docs/22 §1). */
export function useBeginning({ isOpen, go, write }: Asked): Entry[] {
  const { data: me } = useMe();
  const may = (right: string) => !right || (me?.permissions.includes(right) ?? false);
  const day = useQuery({
    queryKey: queryKeys.dayOf("MINE"),
    queryFn: () => fetchDay("MINE"),
    enabled: isOpen && may(TODAY_VIEW),
    retry: false,
  });
  const first = day.data?.items[0];
  const start: Entry[] = first
    ? [
        {
          id: first.id,
          group: "start",
          label: [first.title, customerOf(first)].filter(Boolean).join(", "),
          detail: `${reasonOf(first)}, ${leftOf(first, new Date())}`,
          icon: <Sun {...LOOK} />,
          run: () => {
            go(addressOf(first, me?.id) ?? "/dzis");
          },
        },
      ]
    : [];
  const examples = EXAMPLES.filter(({ right }) => may(right)).map<Entry>(({ text, icon }) => ({
    id: text,
    group: "examples",
    label: text,
    detail: texts.example,
    icon,
    verb: texts.write,
    run: () => {
      write(text);
    },
  }));
  return [...start, ...examples];
}
