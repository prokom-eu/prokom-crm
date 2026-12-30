import { Plus } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { choicesOf } from "@/features/customers/lib/customers";
import { CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog } from "@/features/forms/components/FormDialog";
import { queryKeys } from "@/shared/api/queryKeys";
import { ApiProblem } from "@/shared/api/problem";
import { LINES } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { TextArea } from "@/shared/ui/TextArea";

import { addCase, type CaseSource, type Process } from "../api";
import { SOURCES, texts } from "../texts";
import { CustomerField } from "./CustomerField";

const { add } = texts;
const nameFor = ({ line, kind }: Process) => `${line} ${kind}`;

export function NewCase({ processes }: { processes: Process[] }) {
  const { data: me } = useMe();
  const seesCustomers = me?.permissions.includes(CUSTOMERS_VIEW) ?? false;
  const options = processes.map((process) => ({
    value: nameFor(process),
    label: process.kind === "SALE" ? LINES[process.line] : process.name,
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
        const process = known.find((one) => nameFor(one) === read("process"));
        if (!process)
          return Promise.reject(
            new ApiProblem(400, { code: "invalid", errors: { process: [add.noLine] } }),
          );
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
            // why: linii nie da się potem zmienić, więc nikt nie wybiera jej przez przeoczenie.
            start={options.length === 1 ? (options[0]?.value ?? "") : ""}
            error={mistake("process")}
          />
          {seesCustomers && (
            <CustomerField hint={add.customerLater} error={mistake("case.customer_id")} />
          )}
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
