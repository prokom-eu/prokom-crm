import { useMe } from "@/features/account/hooks/useMe";
import type { Process } from "@/features/cases/api";
import { PersonField } from "@/features/cases/components/PersonField";
import { LINE_CHOICES } from "@/features/customers/lib/customers";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { ManyField } from "@/features/forms/components/ManyField";
import { type Line, LINES } from "@/shared/lines";
import { Field } from "@/shared/ui/Field";
import { TextArea } from "@/shared/ui/TextArea";

import type { Draft } from "../api";
import type { Written } from "../hooks/useWritten";
import { LONGEST_TEXT } from "../lib/capture";
import { LONGEST, processName, titleOf } from "../lib/finish";
import { texts } from "../texts";
import { NewCustomerFields } from "./NewCustomerFields";
import { WhoseField } from "./WhoseField";

const { finish } = texts;

interface Props {
  draft: Draft;
  processes: Process[];
  written: Written;
  mistake: Mistake;
}

export function CaseFields({ draft, processes, written, mistake }: Props) {
  const options = processes.map((process) => ({
    value: processName(process),
    label: process.kind === "SALE" ? LINES[process.line] : process.name,
  }));
  return (
    <>
      <Field
        label={finish.title}
        name="title"
        maxLength={LONGEST.case}
        required
        defaultValue={written.of("title", titleOf(draft, LONGEST.case))}
        error={mistake("case.title")}
      />
      <ChoiceField
        label={finish.line}
        name="process"
        options={options}
        // why: linii nie da się potem zmienić, więc nikt nie wybiera jej przez przeoczenie.
        start={written.of("process", options.length === 1 ? options[0]?.value : "")}
        error={mistake("process")}
        onChange={(value) => {
          written.keep("process", value);
        }}
      />
      <WhoseField
        draft={draft}
        at="case.new_customer"
        canAddNew
        written={written}
        mistake={mistake}
      />
      <TextArea
        label={finish.need}
        name="description"
        maxLength={LONGEST_TEXT}
        defaultValue={written.of("description", draft.text)}
      />
    </>
  );
}

export const CustomerFields = ({ draft, processes, written, mistake }: Props) => (
  <>
    <NewCustomerFields draft={draft} at="customer" written={written} mistake={mistake} />
    <ManyField
      label={finish.lines}
      name="lines"
      options={LINE_CHOICES}
      start={linesOf(written, processes)}
      error={mistake("customer.lines")}
      onChange={(lines) => {
        written.keep("lines", lines.join());
      }}
    />
  </>
);

/** Kto pracuje w jednej linii, nie musi jej wskazywać. */
function linesOf(written: Written, processes: Process[]): Line[] {
  const own = [...new Set(processes.map(({ line }) => line))];
  const start = written.of("lines", own.length === 1 ? own.join() : "");
  return start.split(",").filter((line): line is Line => line in LINES);
}

export function TaskFields({ draft, written, mistake }: Props) {
  const { data: me } = useMe();
  return (
    <>
      <Field
        label={finish.toDo}
        name="title"
        maxLength={LONGEST.task}
        required
        defaultValue={written.of("title", titleOf(draft, LONGEST.task))}
        error={mistake("task.title")}
      />
      <Field
        label={finish.until}
        name="until"
        type="datetime-local"
        required
        defaultValue={written.of("until")}
        error={mistake("task.due_at")}
      />
      <PersonField
        label={finish.who}
        name="who"
        start={written.of("who", me?.id)}
        error={mistake("task.assignee_id")}
        onChange={(person) => {
          written.keep("who", person);
        }}
      />
      <WhoseField draft={draft} at="task" written={written} mistake={mistake} />
    </>
  );
}
