import { useMutation, useQueryClient } from "@tanstack/react-query";

import { FormDialog, type Mistake } from "@/features/forms/components/FormDialog";
import { adviceFromServer, isOutdated } from "@/features/forms/lib/advice";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatWhen, momentToApi, momentToField } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { HeroCard } from "@/shared/ui/HeroCard";
import { useToast } from "@/shared/ui/Toast";

import { answerCase, type CaseRow, changeNextStep } from "../api";
import { cardTexts } from "../cardTexts";
import { TakeCase } from "./CaseActions";

const { next } = cardTexts;

/** Co teraz zrobić w tej sprawie. Bez opiekuna: weź ją. */
export function NextStep({ row, canEdit }: { row: CaseRow; canEdit: boolean }) {
  if (!row.owner_id || !row.next_step_at)
    return (
      <HeroCard
        title={next.free}
        text={next.freeText(formatWhen(row.answer_by))}
        actions={canEdit && <TakeCase row={row} tone="onColor" size="regular" />}
      />
    );
  return (
    <HeroCard
      eyebrow={next.eyebrow(formatWhen(row.next_step_at))}
      title={row.next_step}
      actions={
        canEdit && (
          <>
            <ChangeNextStep row={row} />
            {!row.answered_at && <Answered id={row.id} />}
          </>
        )
      }
    />
  );
}

function ChangeNextStep({ row }: { row: CaseRow }) {
  return (
    <FormDialog
      title={next.title}
      submit={next.submit}
      done={next.done}
      refreshes={queryKeys.cases}
      item={row}
      trigger={<Button tone="onColor">{next.open}</Button>}
      save={(read, _key, { id, version }) =>
        changeNextStep(id, { version, next_step: readNextStep(read) })
      }
    >
      {(mistake, opened) => <NextStepFields mistake={mistake} start={opened} />}
    </FormDialog>
  );
}

function Answered({ id }: { id: string }) {
  const client = useQueryClient();
  const toast = useToast();
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.cases });
  const { mutate, isPending } = useMutation({
    mutationFn: () => answerCase(id),
    onSuccess: async () => {
      await refresh();
      toast.show(next.answered);
    },
    onError: (error) => {
      toast.show(adviceFromServer(error));
      if (isOutdated(error)) void refresh();
    },
  });
  return (
    <Button
      tone="onColorQuiet"
      busy={isPending}
      onClick={() => {
        mutate();
      }}
    >
      {next.answer}
    </Button>
  );
}

interface Fields {
  mistake: Mistake;
  start?: Pick<CaseRow, "next_step" | "next_step_at">;
}

export const NextStepFields = ({ mistake, start }: Fields) => (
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

export const readNextStep = (read: Read) => ({
  text: read("next_step"),
  at: momentToApi(read("next_step_at")),
});
