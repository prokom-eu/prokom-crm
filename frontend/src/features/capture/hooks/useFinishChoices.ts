import { useMe } from "@/features/account/hooks/useMe";
import { useChoices } from "@/features/cases/hooks/useCaseSearch";
import { CASES_EDIT } from "@/features/cases/permissions";
import { CUSTOMERS_EDIT } from "@/features/customers/permissions";
import { isRefused } from "@/features/forms/lib/advice";
import { TASKS_EDIT } from "@/features/tasks/permissions";

import type { Kind } from "../lib/finish";

const NEEDS: Record<Kind, string> = {
  CASE: CASES_EDIT,
  CUSTOMER: CUSTOMERS_EDIT,
  TASK: TASKS_EDIT,
};

/** Co ta osoba może zrobić ze szkicu. */
export function useFinishChoices() {
  const { data: me } = useMe();
  const choices = useChoices();
  const processes = choices.data?.processes ?? [];
  const kinds = (Object.keys(NEEDS) as Kind[]).filter(
    (kind) => me?.permissions.includes(NEEDS[kind]) && (kind !== "CASE" || processes.length > 0),
  );
  // Odmowa znaczy „nie dla tej osoby”. Awaria nie może po cichu zabrać sprawy z wyboru.
  const isBroken = choices.isError && !choices.data && !isRefused(choices.error);
  return { kinds, processes, choices, isBroken };
}
