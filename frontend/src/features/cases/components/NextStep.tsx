import type { ReactNode } from "react";

import { FormDialog, type Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { momentToApi, momentToField } from "@/shared/format";
import { Field } from "@/shared/ui/Field";

import { type Case, type CaseRow, changeNextStep, reopenCase } from "../api";
import { cardTexts } from "../cardTexts";
import { PersonField } from "./PersonField";

const { next, closed, about } = cardTexts;

interface StepProps {
  row: Pick<CaseRow, "id" | "version" | "next_step" | "next_step_at">;
  /** Bez przycisku okno jest otwarte od razu. */
  trigger?: ReactNode;
  onClose?: () => void;
}

export const ChangeNextStep = ({ row, trigger, onClose }: StepProps) => (
  <FormDialog
    title={next.title}
    submit={next.submit}
    done={next.done}
    refreshes={queryKeys.cases}
    item={row}
    trigger={trigger}
    {...(onClose && { onClose })}
    save={(read, _key, { id, version }) =>
      changeNextStep(id, { version, next_step: readNextStep(read) })
    }
  >
    {(mistake, opened) => <NextStepFields mistake={mistake} start={opened} />}
  </FormDialog>
);

/** Kto odszedł z firmy, sprawy już nie poprowadzi, więc przy otwieraniu można wybrać kogoś innego. */
export const ReopenCase = ({ card, trigger }: { card: Case; trigger: ReactNode }) => (
  <FormDialog
    title={closed.formTitle}
    submit={closed.submit}
    done={closed.done}
    refreshes={queryKeys.cases}
    item={card}
    trigger={trigger}
    save={(read, _key, { row, may_give }) =>
      reopenCase(row.id, {
        version: row.version,
        next_step: readNextStep(read),
        ...(may_give && { owner_id: read("owner_id") }),
      })
    }
  >
    {(mistake, { row, may_give }) => (
      <>
        <NextStepFields mistake={mistake} />
        {may_give && (
          <PersonField
            label={about.owner}
            name="owner_id"
            line={row.line}
            start={row.owner_id ?? ""}
            error={mistake("owner_id")}
          />
        )}
      </>
    )}
  </FormDialog>
);

interface Fields {
  mistake: Mistake;
  start?: Pick<CaseRow, "next_step" | "next_step_at">;
}

const NextStepFields = ({ mistake, start }: Fields) => (
  <>
    <Field
      label={next.what}
      hint={next.whatHint}
      name="next_step"
      maxLength={300}
      required
      defaultValue={start?.next_step}
      error={mistake("next_step.text")}
    />
    <Field
      label={next.until}
      name="next_step_at"
      type="datetime-local"
      required
      defaultValue={start?.next_step_at ? momentToField(start.next_step_at) : ""}
      error={mistake("next_step.at")}
    />
  </>
);

const readNextStep = (read: Read) => ({
  text: read("next_step"),
  at: momentToApi(read("next_step_at")),
});
