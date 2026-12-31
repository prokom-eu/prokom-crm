import { useState } from "react";

import { CustomerField } from "@/features/cases/components/CustomerField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { adviceFromServer } from "@/features/forms/lib/advice";
import type { Read } from "@/features/forms/lib/read";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { momentToField } from "@/shared/format";
import { Button } from "@/shared/ui/Button";

import { addTask, type NewTask } from "../api";
import { texts } from "../texts";
import { readTask, TaskFields } from "./TaskForms";

const { proposed } = texts;

interface Props {
  /** To, co miało pójść albo poszło do serwera, razem z kluczem tamtej próby. */
  order: { key: string; body: NewTask };
  customer: { id: string; name: string } | null;
  /** Dlaczego poprzednia próba się nie udała. */
  error: Error | undefined;
  onClose: () => void;
  onSaved: () => void;
}

// why: fokus na przycisku albo polu sprawiłby, że drugi Enter zamknie okno albo zapisze bez patrzenia.
const focusIt = (element: HTMLElement | null) => element?.focus();

function reasonOf(error: Error | undefined): string {
  if (!error) return proposed.check;
  return error instanceof ApiProblem ? adviceFromServer(error) : proposed.unknown;
}

/** Zadanie ze zdania, w którym czegoś brakuje, coś jest niepewne albo zapis się nie udał. */
export function ProposedTask({ order, customer, error, onClose, onSaved }: Props) {
  const [known, setKnown] = useState(customer);
  const bodyOf = (read: Read): NewTask => {
    const customer_id = read("customer_id") || known?.id;
    const due_at = order.body.task.due_at;
    const isSameTime = due_at !== "" && read("until") === momentToField(due_at);
    const task = readTask(read);
    return {
      about: customer_id ? { customer_id } : null,
      // why: serwer pozna powtórkę tylko po takim samym zapisie terminu.
      task: isSameTime ? { ...task, due_at } : task,
    };
  };
  return (
    <FormDialog
      title={texts.screen.new}
      submit={texts.tasks.add.submit}
      done={texts.tasks.add.done}
      refreshes={queryKeys.cases}
      item={order}
      onClose={onClose}
      onSaved={onSaved}
      save={(read, key) => {
        const body = bodyOf(read);
        return addTask(body, isSame(body, order.body) ? order.key : key);
      }}
    >
      {(mistake, { body: { task } }) => (
        <>
          <p ref={focusIt} tabIndex={-1} className="text-ink-muted outline-none">
            {reasonOf(error)}
          </p>
          <TaskFields mistake={mistake} start={{ ...task, due_at: task.due_at || undefined }} />
          {customer && (
            <CustomerField
              key={known?.id}
              start={known}
              hint={proposed.customerHint}
              error={mistake("about.customer_id")}
            />
          )}
          {known && (
            <Button
              tone="quiet"
              size="inRow"
              className="self-start"
              onClick={() => {
                setKnown(null);
              }}
            >
              {proposed.noCustomer}
            </Button>
          )}
        </>
      )}
    </FormDialog>
  );
}

const isSame = (one: NewTask, other: NewTask) =>
  one.about?.customer_id === other.about?.customer_id &&
  one.task.title === other.task.title &&
  one.task.assignee_id === other.task.assignee_id &&
  one.task.due_at === other.task.due_at;
