import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";

import { isLoginPage, loginAddress } from "@/features/auth/lib/addresses";
import { ApiProblem } from "@/shared/api/problem";
import { leaveTo } from "@/shared/navigation";

const ATTEMPTS = 3;

export function createQueryClient(): QueryClient {
  return new QueryClient({
    queryCache: new QueryCache({ onError: leaveWhenSessionEnded }),
    mutationCache: new MutationCache({ onError: leaveWhenSessionEnded }),
    defaultOptions: {
      // why: powrót sieci to nie praca. Porzucona karta przedłużałaby sesję przy każdym zerwaniu Wi-Fi.
      queries: { retry: mayRetry, refetchOnReconnect: false },
      // why: bez sieci od razu mówimy o kłopocie, zamiast po cichu czekać z zapisem.
      // `gcTime`: hasło i kody zapasowe znikają z pamięci razem z ekranem, na którym były.
      mutations: { networkMode: "always", gcTime: 0 },
    },
  });
}

function leaveWhenSessionEnded(error: Error) {
  const { pathname, search } = window.location;
  if (!(error instanceof ApiProblem) || error.status !== 401 || isLoginPage(pathname)) return;
  leaveTo(loginAddress(pathname + search, { sessionEnded: true }));
}

/** Odmowa nie zmieni się od powtarzania; brak sieci i awaria mogą. */
function mayRetry(failures: number, error: Error) {
  const isRefusal = error instanceof ApiProblem && error.status < 500;
  return !isRefusal && failures < ATTEMPTS;
}
