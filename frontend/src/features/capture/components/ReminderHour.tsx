import { useQuery } from "@tanstack/react-query";

import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { changeReminderHour, fetchReminderHour } from "../api";
import { texts } from "../texts";

const { hour } = texts;

/** O której system przypomina tej osobie o szkicach z danego dnia. */
export function ReminderHour() {
  const { data } = useQuery({ queryKey: queryKeys.reminderHour, queryFn: fetchReminderHour });
  if (!data) return null;
  return (
    <p className="flex flex-wrap items-center gap-x-4 text-ink-muted">
      {hour.now(data.at)}
      <FormDialog
        title={hour.title}
        text={hour.text}
        submit={hour.submit}
        done={hour.done}
        refreshes={queryKeys.reminderHour}
        item={data}
        trigger={
          <Button tone="quiet" size="inRow">
            {hour.open}
          </Button>
        }
        save={(read) => changeReminderHour(read("at"))}
      >
        {(mistake, { at }) => (
          <Field
            label={hour.at}
            name="at"
            type="time"
            required
            defaultValue={at}
            error={mistake("at")}
          />
        )}
      </FormDialog>
    </p>
  );
}
