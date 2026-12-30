import { useMutation, useQueryClient } from "@tanstack/react-query";

import { adviceFromServer, isOutdated } from "@/features/forms/lib/advice";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { useToast } from "@/shared/ui/Toast";

import { takeCase } from "../api";
import { texts } from "../texts";

/** „Biorę”: kto pierwszy, ten prowadzi, a drugi od razu wie, kto to. */
export function useTake() {
  const client = useQueryClient();
  const toast = useToast();
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.cases });
  return useMutation({
    mutationFn: takeCase,
    onSuccess: async () => {
      await refresh();
      toast.show(texts.take.done);
    },
    onError: (error) => {
      const first = error instanceof ApiProblem && error.owner;
      toast.show(
        [adviceFromServer(error), first && texts.take.first(first)].filter(Boolean).join(" "),
      );
      if (isOutdated(error)) void refresh();
    },
  });
}
