import { CustomerField } from "@/features/cases/components/CustomerField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";

import { addTask } from "../api";
import { texts } from "../texts";
import { readTask, TaskFields } from "./TaskForms";

interface Proposed {
  title: string;
  due_at: string | undefined;
  assignee_id: string | undefined;
  customer: { id: string; name: string } | null;
}

/** Zadanie ze zdania, w którym czegoś brakuje albo coś jest niepewne. */
export const ProposedTask = ({
  proposed,
  onClose,
}: {
  proposed: Proposed;
  onClose: () => void;
}) => (
  <FormDialog
    title={texts.screen.new}
    text={texts.screen.check}
    submit={texts.tasks.add.submit}
    done={texts.tasks.add.done}
    refreshes={queryKeys.cases}
    item={proposed}
    onClose={onClose}
    save={(read, key, { customer }) => {
      const customer_id = read("customer_id") || customer?.id;
      return addTask({ about: customer_id ? { customer_id } : null, task: readTask(read) }, key);
    }}
  >
    {(mistake, opened) => (
      <>
        <TaskFields mistake={mistake} start={opened} />
        {opened.customer && (
          <CustomerField start={opened.customer} error={mistake("about.customer_id")} />
        )}
      </>
    )}
  </FormDialog>
);
