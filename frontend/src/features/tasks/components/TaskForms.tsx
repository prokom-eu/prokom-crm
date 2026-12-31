import { Plus } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { CustomerField } from "@/features/cases/components/CustomerField";
import { PersonField } from "@/features/cases/components/PersonField";
import { CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { FormDialog, type Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { momentToApi, momentToField } from "@/shared/format";
import type { Line } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addTask, changeTask, type Task } from "../api";
import { texts } from "../texts";

const { add, change } = texts.tasks;

/** Zadanie przy sprawie. */
export const AddTask = ({ row }: { row: CaseRow }) => (
  <FormDialog
    title={add.open}
    submit={add.submit}
    done={add.done}
    refreshes={queryKeys.cases}
    item={row}
    trigger={
      <Button tone="quiet" size="inRow">
        {add.open}
      </Button>
    }
    save={(read, key, { id }) => addTask({ about: { case_id: id }, task: readTask(read) }, key)}
  >
    {(mistake, { line }) => <TaskFields mistake={mistake} line={line} />}
  </FormDialog>
);

/** Zadanie z listy: o niczym więcej albo o kliencie. */
export function NewTask() {
  const { data: me } = useMe();
  return (
    <FormDialog
      title={texts.screen.new}
      text={texts.screen.newText}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.cases}
      item={null}
      trigger={
        <Button>
          <Plus aria-hidden className="size-4.5" />
          {texts.screen.new}
        </Button>
      }
      save={(read, key) => {
        const customer_id = read("customer_id");
        return addTask({ about: customer_id ? { customer_id } : null, task: readTask(read) }, key);
      }}
    >
      {(mistake) => (
        <>
          <TaskFields mistake={mistake} />
          {me?.permissions.includes(CUSTOMERS_VIEW) && (
            <CustomerField error={mistake("about.customer_id")} />
          )}
        </>
      )}
    </FormDialog>
  );
}

interface ChangeProps {
  task: Task;
  line: Line | undefined;
  onClose: () => void;
}

/** Otwiera je `useTaskChange`, bo okno w wierszu zniknęłoby razem z nim i z wpisanym tekstem. */
export const ChangeTask = ({ task, line, onClose }: ChangeProps) => (
  <FormDialog
    title={change.title}
    submit={change.submit}
    done={change.done}
    refreshes={queryKeys.cases}
    item={task}
    onClose={onClose}
    save={(read, _key, { id, version, due_at }) => {
      const wanted = readTask(read);
      // why: pole nie zna sekund, a nietknięty, miniony termin nie może wyglądać na nowy.
      const isSame = read("until") === momentToField(due_at);
      return changeTask(id, { version, task: isSame ? { ...wanted, due_at } : wanted });
    }}
  >
    {(mistake, opened) => <TaskFields mistake={mistake} line={line} start={opened} />}
  </FormDialog>
);

interface Fields {
  mistake: Mistake;
  line?: Line | undefined;
  start?: { title?: string; due_at?: string | undefined; assignee_id?: string | undefined };
}

export function TaskFields({ mistake, line, start }: Fields) {
  const { data: me } = useMe();
  return (
    <>
      <Field
        label={add.what}
        name="what"
        maxLength={300}
        required
        defaultValue={start?.title}
        error={mistake("task.title")}
      />
      <Until start={start?.due_at} error={mistake("task.due_at")} />
      <PersonField
        label={add.who}
        name="who"
        line={line}
        start={start?.assignee_id ?? me?.id ?? ""}
        error={mistake("task.assignee_id")}
      />
    </>
  );
}

export const readTask = (read: Read) => ({
  title: read("what"),
  assignee_id: read("who"),
  due_at: momentToApi(read("until")),
});

interface UntilProps {
  start?: string | undefined;
  error: string | undefined;
}

export const Until = ({ start, error }: UntilProps) => (
  <Field
    label={add.until}
    name="until"
    type="datetime-local"
    required
    defaultValue={start && momentToField(start)}
    error={error}
  />
);
