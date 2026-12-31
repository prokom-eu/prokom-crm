import { useQuery } from "@tanstack/react-query";
import { Calculator, Clock, ListChecks, Phone, Sun } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { CUSTOMERS_EDIT } from "@/features/customers/permissions";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { moduleScreens } from "@/features/menu/lib/screens";
import { TASKS_EDIT } from "@/features/tasks/permissions";
import { fetchDay } from "@/features/today/api";
import { addressOf, customerOf, layOut, leftOf, reasonOf } from "@/features/today/lib/day";
import { TODAY_VIEW } from "@/features/today/permissions";
import { queryKeys } from "@/shared/api/queryKeys";

import type { Entry } from "../lib/find";
import { texts } from "../texts";

const LOOK = { "aria-hidden": true, className: "size-5" } as const;
const EXAMPLES = [
  {
    text: "przypomnij serwis kasy jutro o 9",
    icon: <Clock {...LOOK} />,
    right: TASKS_EDIT,
    path: "/zadania",
  },
  {
    text: "zadanie wymienić rolki w środę",
    icon: <ListChecks {...LOOK} />,
    right: TASKS_EDIT,
    path: "/zadania",
  },
  { text: "zadzwoń do Anny", icon: <Phone {...LOOK} />, right: CUSTOMERS_EDIT, path: "/klienci" },
  { text: "1200 netto", icon: <Calculator {...LOOK} />, right: "", path: "" },
];

interface Asked {
  isOpen: boolean;
  go: (address: string) => void;
  write: (text: string) => void;
}

/** Pusty pasek: jedna rzecz do zrobienia teraz i przykłady zdań (docs/22 §1). */
export function useBeginning({ isOpen, go, write }: Asked): Entry[] {
  const { data: me } = useMe();
  const { data: menu } = useMenu();
  /** Ekranu wyłączonego klocka nie ma w menu, a prawo do niego zostaje. */
  const may = (right: string, path: string) =>
    !right ||
    ((me?.permissions.includes(right) ?? false) &&
      moduleScreens(menu).some((screen) => screen.path === path));
  const day = useQuery({
    queryKey: queryKeys.dayOf("MINE"),
    queryFn: () => fetchDay("MINE"),
    enabled: isOpen && may(TODAY_VIEW, "/dzis"),
    retry: false,
  });
  const { first } = layOut(day.data?.items ?? []);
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
  const examples = EXAMPLES.filter(({ right, path }) => may(right, path)).map<Entry>(
    ({ text, icon }) => ({
      id: text,
      group: "examples",
      label: text,
      detail: texts.example,
      icon,
      verb: texts.write,
      run: () => {
        write(text);
      },
    }),
  );
  return [...start, ...examples];
}
