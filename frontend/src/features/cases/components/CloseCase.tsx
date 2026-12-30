import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { TextArea } from "@/shared/ui/TextArea";

import { type CaseRow, type Choices, closeCase } from "../api";
import { cardTexts } from "../cardTexts";
import { texts } from "../texts";

const { close } = cardTexts;
const OUTCOMES = [
  { outcome: "WON", tone: "primary" },
  { outcome: "LOST", tone: "neutral" },
  { outcome: "CANCELLED", tone: "quiet" },
] as const;

interface Props {
  row: CaseRow;
  reasons: Choices["reasons"];
  /** Bez przycisków okno otwarte wcześniej zostaje razem z wpisanym tekstem. */
  isShown: boolean;
}

/** Wynik wymaga powodu z listy, a zdanie dopisuje się tylko, gdy jest po co. */
export function CloseCase({ row, reasons, isShown }: Props) {
  return (
    <div className="flex flex-wrap gap-2.5">
      {OUTCOMES.map(({ outcome, tone }) => (
        <FormDialog
          key={outcome}
          title={close.title[outcome]}
          submit={close.submit}
          done={close.done(texts.outcome[outcome])}
          refreshes={queryKeys.cases}
          item={row}
          trigger={isShown && <Button tone={tone}>{close.open[outcome]}</Button>}
          save={(read, _key, { id, version }) =>
            closeCase(id, { version, outcome, reason_id: read("reason_id"), why: read("why") })
          }
        >
          {(mistake) => (
            <>
              <ChoiceField
                label={close.reason}
                name="reason_id"
                options={reasons
                  .filter((reason) => reason.outcome === outcome)
                  .map(({ id, name }) => ({ value: id, label: name }))}
                start=""
                error={mistake("reason_id") && close.choose}
              />
              <TextArea label={close.why} name="why" maxLength={500} rows={2} />
            </>
          )}
        </FormDialog>
      ))}
    </div>
  );
}
