import { useSearchParams } from "next/navigation";

import type { Whose } from "../api";

const [PARAM, COMPANY] = ["kto", "firma"];

/** Czyj dzień jest w adresie, więc wraca po „Wstecz” z karty sprawy. */
export function useWhose(canOversee: boolean) {
  const asked = useSearchParams().get(PARAM);
  const chosen: Whose = asked === COMPANY ? "COMPANY" : (asked ?? "MINE");
  const change = (whose: Whose) => {
    const value = whose === "COMPANY" ? COMPANY : whose;
    window.history.replaceState(null, "", whose === "MINE" ? "/dzis" : `/dzis?${PARAM}=${value}`);
  };
  return { whose: canOversee ? chosen : "MINE", change };
}
