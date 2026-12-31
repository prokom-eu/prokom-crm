import { useState } from "react";

import type { Entry, Group } from "../lib/find";

const MOST = 3;
/** Szkic po dokończeniu znika, więc nie ma do czego wracać. */
const FOUND = new Set<Group>(["recent", "customers", "cases"]);

/** Ostatnio otwarte z paska. */
export function useRecent() {
  // why: nazwy klientów nie mają zostać w przeglądarce, więc tylko w pamięci, do odświeżenia strony.
  const [recent, setRecent] = useState<Entry[]>([]);
  const remember = (entry: Entry) => {
    if (!FOUND.has(entry.group)) return;
    setRecent((before) => {
      const others = before.filter(({ id }) => id !== entry.id);
      return [{ ...entry, group: "recent" as const }, ...others].slice(0, MOST);
    });
  };
  return { recent, remember };
}
