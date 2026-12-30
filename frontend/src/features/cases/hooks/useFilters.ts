import { useSearchParams } from "next/navigation";

import { addressOf, type Filters, filtersFrom } from "../lib/cases";

/** Filtry w adresie: zostają po odświeżeniu i po powrocie z karty sprawy. */
export function useFilters() {
  const params = useSearchParams();
  const filters = filtersFrom(params);
  const change = (changed: Partial<Filters>) => {
    // why: bez nowego wpisu w historii, żeby „Wstecz” nie cofało filtr po filtrze.
    window.history.replaceState(null, "", addressOf({ ...filters, ...changed }));
  };
  return { filters, change };
}
