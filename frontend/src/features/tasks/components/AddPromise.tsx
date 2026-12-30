import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { PersonField } from "@/features/cases/components/PersonField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { momentToApi } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { givePromise } from "../api";
import { texts } from "../texts";
import { Until } from "./TaskForms";

export function AddPromise({ row }: { row: CaseRow }) {
  const { data: me } = useMe();
  const { add } = texts.promises;
  return (
    <FormDialog
      title={add.open}
      text={add.text}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.cases}
      item={row}
      trigger={
        <Button tone="quiet" size="inRow">
          {add.open}
        </Button>
      }
      save={(read, key, { id }) =>
        givePromise(
          {
            about: { case_id: id },
            promise: {
              text: read("what"),
              promised_by: read("who"),
              due_at: momentToApi(read("until")),
            },
          },
          key,
        )
      }
    >
      {(mistake, { line }) => (
        <>
          <Field
            label={add.what}
            name="what"
            maxLength={300}
            required
            error={mistake("promise.text")}
          />
          <Until error={mistake("promise.due_at")} />
          <PersonField
            label={add.who}
            name="who"
            line={line}
            start={me?.id ?? ""}
            error={mistake("promise.promised_by")}
          />
        </>
      )}
    </FormDialog>
  );
}
