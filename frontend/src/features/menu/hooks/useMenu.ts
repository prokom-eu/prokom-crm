import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";

import { fetchMenu } from "../api";

/** Wszystko, co osoba może otworzyć. Czego tu nie ma, tego panel nie pokazuje (docs/05 §6). */
export const useMenu = () => useQuery({ queryKey: queryKeys.menu, queryFn: fetchMenu });
