import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchMe } from "../api";

export const useMe = () => useQuery({ queryKey: queryKeys.me, queryFn: fetchMe });
