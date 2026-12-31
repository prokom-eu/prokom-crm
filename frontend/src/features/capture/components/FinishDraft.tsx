import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { useMe } from "@/features/account/hooks/useMe";
import { useChoices } from "@/features/cases/hooks/useCaseSearch";
import { caseAddress } from "@/features/cases/lib/cases";
import { CASES_EDIT } from "@/features/cases/permissions";
import { customerAddress } from "@/features/customers/lib/customers";
import { CUSTOMERS_EDIT } from "@/features/customers/permissions";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { TASKS_EDIT } from "@/features/tasks/permissions";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";

import { type Draft, finishDraft } from "../api";
import { finishedOf, type Kind } from "../lib/finish";
import { texts } from "../texts";
import { FinishFields } from "./FinishFields";

const { finish } = texts;
const NEEDS: Record<Kind, string> = {
  CASE: CASES_EDIT,
  CUSTOMER: CUSTOMERS_EDIT,
  TASK: TASKS_EDIT,
};

/** Szkic staje się sprawą, klientem albo zadaniem. Prowadzi od razu tam, gdzie jest dalsza praca. */
export function FinishDraft({ draft }: { draft: Draft }) {
  const { data: me } = useMe();
  const { data: choices, isPending } = useChoices();
  const router = useRouter();
  const client = useQueryClient();
  const processes = choices?.processes ?? [];
  const kinds = (Object.keys(NEEDS) as Kind[]).filter(
    (kind) => me?.permissions.includes(NEEDS[kind]) && (kind !== "CASE" || processes.length > 0),
  );
  // why: okno otwarte przed wczytaniem linii ukryłoby sprawę, czyli najczęstszy wybór.
  if (isPending) return <Button busy>{finish.open}</Button>;
  if (kinds.length === 0) return null;
  return (
    <FormDialog
      title={finish.open}
      submit={finish.submit}
      done={finish.done}
      refreshes={queryKeys.drafts}
      item={draft}
      trigger={<Button>{finish.open}</Button>}
      save={async (read, key, opened) =>
        finishDraft(opened.id, finishedOf(read, opened, processes), key)
      }
      onSaved={(read, { id }) => {
        void client.invalidateQueries({ queryKey: queryKeys.cases });
        void client.invalidateQueries({ queryKey: queryKeys.customers });
        const kind = read("kind") as Kind;
        if (kind === "CASE") router.push(caseAddress(id));
        if (kind === "CUSTOMER") router.push(customerAddress(id));
      }}
    >
      {(mistake, opened) => (
        <FinishFields draft={opened} kinds={kinds} processes={processes} mistake={mistake} />
      )}
    </FormDialog>
  );
}
