import { useSearchParams } from "next/navigation";
import { useState } from "react";

import { addressOf, type Filters, filtersFrom } from "../lib/cases";

/** Filtry w adresie: zostają po odświeżeniu i po powrocie z karty sprawy. */
export function useFilters() {
  const params = useSearchParams();
  const [filters, setFilters] = useState(() => filtersFrom(params));
  const change = (changed: Partial<Filters>) => {
    const next = { ...filters, ...changed };
    setFilters(next);
    // why: bez nowego wpisu w historii, żeby „Wstecz” nie cofało filtr po filtrze.
    window.history.replaceState(null, "", addressOf(next));
  };
  return { filters, change };
}
