import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { caseAddress } from "@/features/cases/lib/cases";
import { customerAddress } from "@/features/customers/lib/customers";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";

import { type Draft, finishDraft } from "../api";
import { useFinishChoices } from "../hooks/useFinishChoices";
import { finishedOf, type Kind } from "../lib/finish";
import { texts } from "../texts";
import { FinishFields } from "./FinishFields";

const { finish } = texts;

/** Szkic staje się sprawą, klientem albo zadaniem. Prowadzi od razu tam, gdzie jest dalsza praca. */
export function FinishDraft({ draft, onClose }: { draft: Draft; onClose: () => void }) {
  const { processes } = useFinishChoices();
  const router = useRouter();
  const client = useQueryClient();
  return (
    <FormDialog
      title={finish.open}
      submit={finish.submit}
      done={finish.done}
      refreshes={queryKeys.drafts}
      item={draft}
      onClose={onClose}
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
      {(mistake, opened) => <FinishFields draft={opened} mistake={mistake} />}
    </FormDialog>
  );
}
