import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchOwners } from "../api";

/** Kto może opiekować się klientem. */
export const useOwners = () =>
  useQuery({ queryKey: queryKeys.customerOwners, queryFn: fetchOwners });
