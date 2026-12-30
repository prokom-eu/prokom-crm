import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import type { Line } from "@/shared/lines";

import { fetchOwners } from "../api";

/** Osoby, które mogą prowadzić sprawę tej linii. Bez linii: wszystkie. */
export const useOwners = (line?: Line) =>
  useQuery({
    queryKey: queryKeys.caseOwners,
    queryFn: fetchOwners,
    select: (owners) => owners.filter(({ lines }) => !line || lines.includes(line)),
  });
