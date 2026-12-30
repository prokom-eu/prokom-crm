import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { PersonField } from "@/features/cases/components/PersonField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { momentToApi } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addTask, givePromise } from "../api";
import { texts } from "../texts";

const trigger = (text: string) => (
  <Button tone="quiet" size="inRow">
    {text}
  </Button>
);

export function AddTask({ row }: { row: CaseRow }) {
  const { data: me } = useMe();
  const { add } = texts.tasks;
  return (
    <FormDialog
      title={add.open}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.cases}
      item={row}
      trigger={trigger(add.open)}
      save={(read, key, { id }) =>
        addTask(
          {
            about: { case_id: id },
            task: {
              title: read("what"),
              assignee_id: read("who"),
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
            error={mistake("task.title")}
          />
          <Until error={mistake("task.due_at")} />
          <PersonField
            label={add.who}
            name="who"
            line={line}
            start={me?.id ?? ""}
            error={mistake("task.assignee_id") && add.choose}
          />
        </>
      )}
    </FormDialog>
  );
}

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
      trigger={trigger(add.open)}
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
            error={mistake("promise.promised_by") && texts.tasks.add.choose}
          />
        </>
      )}
    </FormDialog>
  );
}

const Until = ({ error }: { error: string | undefined }) => (
  <Field label={texts.tasks.add.until} name="until" type="datetime-local" required error={error} />
);
