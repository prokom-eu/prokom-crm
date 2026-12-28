import { useMutation, useMutationState, useQuery, useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import { ApiProblem } from "@/shared/api/problem";
import { useToast } from "@/shared/ui/Toast";

import { fetchPreferences, savePreferences } from "../api";
import { type Preferences, type PreferencesChange, USUAL_LOOK } from "../lib/preferences";
import { texts } from "../texts";

const KEY = queryKeys.preferences;

/**
 * To, co zapisał serwer, a na tym zmiany, które jeszcze do niego idą. Dzięki temu wygląd zmienia
 * się od razu, a nieprzyjęta zmiana znika sama i nie zabiera ze sobą następnej.
 */
export function usePreferences(): Preferences {
  // why: dane wpisuje serwer strony (`Providers`), a potem zmienia je tylko ta osoba.
  const { data: saved = USUAL_LOOK } = useQuery({
    queryKey: KEY,
    queryFn: fetchPreferences,
    staleTime: Infinity,
  });
  const onTheWay = useMutationState({
    filters: { mutationKey: KEY, status: "pending" },
    select: (mutation) => mutation.state.variables as PreferencesChange,
  });
  return Object.assign({}, saved, ...onTheWay) as Preferences;
}

function adviceFor(error: Error): string {
  if (!(error instanceof ApiProblem)) return texts.notSaved.offline;
  return error.status === 401 ? texts.notSaved.loggedOut : texts.notSaved.refused;
}

export function useChangePreferences() {
  const client = useQueryClient();
  const toast = useToast();
  const { mutate } = useMutation({
    mutationKey: KEY,
    mutationFn: savePreferences,
    // why: bez sieci od razu mówimy o kłopocie, zamiast po cichu czekać z zapisem.
    networkMode: "always",
    // Po kolei, żeby na serwerze została ostatnia decyzja.
    scope: { id: "preferences" },
    onSuccess: (saved) => {
      client.setQueryData(KEY, saved);
    },
    onError: (error) => {
      toast.show(adviceFor(error));
    },
  });
  return mutate;
}
