import { useMutation, useQueryClient } from "@tanstack/react-query";

import { adviceFromServer, isOutdated } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { useToast } from "@/shared/ui/Toast";

/** Odhaczenie zadania albo obietnicy. */
export function useFinish(finish: () => Promise<unknown>) {
  const client = useQueryClient();
  const toast = useToast();
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.cases });
  return useMutation({
    mutationFn: finish,
    onSuccess: refresh,
    onError: (error) => {
      toast.show(adviceFromServer(error));
      if (isOutdated(error)) void refresh();
    },
  });
}
