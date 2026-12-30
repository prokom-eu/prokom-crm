import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { HeroCard } from "@/shared/ui/HeroCard";

import { type Case, reopenCase } from "../api";
import { cardTexts } from "../cardTexts";
import { NextStepFields, readNextStep } from "./NextStep";

const { closed } = cardTexts;

/** Jak się skończyło i dlaczego. */
export function ClosedCase({ card, canEdit }: { card: Case; canEdit: boolean }) {
  const { row, closed_at, reason, why } = card;
  if (row.state === "OPEN") return null;
  return (
    <HeroCard
      {...(closed_at ? { eyebrow: formatDate(closed_at) } : {})}
      title={`${closed.title[row.state]}: ${reason}`}
      text={why}
      actions={
        canEdit && (
          <FormDialog
            title={closed.formTitle}
            submit={closed.submit}
            done={closed.done}
            refreshes={queryKeys.cases}
            item={row}
            trigger={<Button tone="onColor">{closed.open}</Button>}
            save={(read, _key, { id, version }) =>
              reopenCase(id, { version, next_step: readNextStep(read) })
            }
          >
            {(mistake) => <NextStepFields mistake={mistake} />}
          </FormDialog>
        )
      }
    />
  );
}
