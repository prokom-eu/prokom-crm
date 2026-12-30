import { Plus } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { choicesOf } from "@/features/customers/lib/customers";
import { CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { LINES } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { TextArea } from "@/shared/ui/TextArea";

import { addCase, type CaseSource, type Process } from "../api";
import { SOURCES, texts } from "../texts";
import { CustomerField } from "./CustomerField";

const { add } = texts;

export function NewCase({ processes }: { processes: Process[] }) {
  const { data: me } = useMe();
  const seesCustomers = me?.permissions.includes(CUSTOMERS_VIEW) ?? false;
  const options = processes.map(({ line, kind, name }, index) => ({
    value: String(index),
    label: kind === "SALE" ? LINES[line] : name,
  }));
  return (
    <FormDialog
      title={add.open}
      text={add.text}
      submit={add.submit}
      done={add.done}
      refreshes={queryKeys.cases}
      item={processes}
      trigger={
        <Button>
          <Plus aria-hidden className="size-4.5" />
          {add.open}
        </Button>
      }
      save={(read, key, known) => {
        const process = known[Number(read("process") || NaN)];
        if (!process) return Promise.reject(new Error("no process"));
        return addCase(
          {
            line: process.line,
            kind: process.kind,
            case: {
              title: read("title"),
              description: read("description"),
              customer_id: read("customer_id") || null,
              source: read("source") as CaseSource,
            },
          },
          key,
        );
      }}
    >
      {(mistake) => (
        <>
          <Field
            label={add.title}
            hint={add.titleHint}
            name="title"
            maxLength={200}
            required
            error={mistake("case.title")}
          />
          <ChoiceField
            label={add.line}
            name="process"
            options={options}
            start={options[0]?.value ?? ""}
          />
          {seesCustomers && <CustomerField error={mistake("case.customer_id")} />}
          <TextArea label={add.need} name="description" maxLength={5000} />
          <ChoiceField
            label={add.source}
            name="source"
            options={choicesOf(SOURCES)}
            start="UNKNOWN"
          />
        </>
      )}
    </FormDialog>
  );
}
