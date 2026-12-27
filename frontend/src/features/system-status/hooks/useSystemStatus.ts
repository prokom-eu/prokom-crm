import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchHealth } from "../api";

export function useSystemStatus() {
  // why: bez ponawiania w tle; o ponownej próbie decyduje człowiek przyciskiem.
  return useQuery({ queryKey: queryKeys.health, queryFn: fetchHealth, retry: false });
}
