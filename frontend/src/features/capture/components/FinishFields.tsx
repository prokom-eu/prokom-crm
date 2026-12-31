import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import type { Process } from "@/features/cases/api";
import { PersonField } from "@/features/cases/components/PersonField";
import { LINE_CHOICES } from "@/features/customers/lib/customers";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { ManyField } from "@/features/forms/components/ManyField";
import { LINES } from "@/shared/lines";
import { Field } from "@/shared/ui/Field";
import { TextArea } from "@/shared/ui/TextArea";

import type { Draft } from "../api";
import { type Kind, processName, titleOf } from "../lib/finish";
import { texts } from "../texts";
import { NewCustomerFields, WhoseField } from "./WhoseField";

const { finish } = texts;

interface Props {
  draft: Draft;
  /** Tylko to, co ta osoba może założyć. */
  kinds: Kind[];
  processes: Process[];
  mistake: Mistake;
}

export function FinishFields({ draft, kinds, processes, mistake }: Props) {
  const [kind, setKind] = useState<Kind>(kinds[0] ?? "TASK");
  return (
    <>
      <p className="rounded-row bg-neutral px-4 py-3 whitespace-pre-line">
        {[draft.text, draft.phone].filter(Boolean).join("\n") || texts.list.noText}
      </p>
      <ChoiceField
        label={finish.what}
        name="kind"
        options={kinds.map((value) => ({ value, label: finish.kinds[value] }))}
        start={kind}
        onChange={setKind}
      />
      {kind === "CASE" && <CaseFields draft={draft} processes={processes} mistake={mistake} />}
      {kind === "CUSTOMER" && (
        <>
          <NewCustomerFields draft={draft} at="customer" mistake={mistake} />
          <ManyField
            label={finish.lines}
            name="lines"
            options={LINE_CHOICES}
            start={[]}
            error={mistake("customer.lines")}
          />
        </>
      )}
      {kind === "TASK" && <TaskFields draft={draft} mistake={mistake} />}
    </>
  );
}

type Part = Pick<Props, "draft" | "mistake">;

function CaseFields({ draft, processes, mistake }: Part & Pick<Props, "processes">) {
  const options = processes.map((process) => ({
    value: processName(process),
    label: process.kind === "SALE" ? LINES[process.line] : process.name,
  }));
  return (
    <>
      <Field
        label={finish.title}
        name="title"
        maxLength={200}
        required
        defaultValue={titleOf(draft)}
        error={mistake("case.title")}
      />
      <ChoiceField
        label={finish.line}
        name="process"
        options={options}
        // why: linii nie da się potem zmienić, więc nikt nie wybiera jej przez przeoczenie.
        start={options.length === 1 ? (options[0]?.value ?? "") : ""}
        error={mistake("process")}
      />
      <WhoseField draft={draft} at="case.new_customer" canAddNew mistake={mistake} />
      <TextArea label={finish.need} name="description" maxLength={5000} defaultValue={draft.text} />
    </>
  );
}

function TaskFields({ draft, mistake }: Part) {
  const { data: me } = useMe();
  return (
    <>
      <Field
        label={finish.toDo}
        name="title"
        maxLength={300}
        required
        defaultValue={titleOf(draft)}
        error={mistake("task.title")}
      />
      <Field
        label={finish.until}
        name="until"
        type="datetime-local"
        required
        error={mistake("task.due_at")}
      />
      <PersonField
        label={finish.who}
        name="who"
        start={me?.id ?? ""}
        error={mistake("task.assignee_id")}
      />
      <WhoseField draft={draft} at="task" mistake={mistake} />
    </>
  );
}
