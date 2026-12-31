import { useState } from "react";

import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { LoadProblem } from "@/features/forms/components/LoadProblem";

import type { Draft } from "../api";
import { useFinishChoices } from "../hooks/useFinishChoices";
import { useWritten } from "../hooks/useWritten";
import { type Kind, losesText } from "../lib/finish";
import { texts } from "../texts";
import { DraftFiles } from "./DraftFiles";
import { CaseFields, CustomerFields, TaskFields } from "./KindFields";

const { finish } = texts;
const FIELDS = { CASE: CaseFields, CUSTOMER: CustomerFields, TASK: TaskFields };

export function FinishFields({ draft, mistake }: { draft: Draft; mistake: Mistake }) {
  const { kinds, processes, choices, isBroken } = useFinishChoices();
  const { written, onChange } = useWritten();
  const [chosen, setChosen] = useState<Kind>();
  const kind = chosen ?? kinds[0] ?? "TASK";
  const Fields = FIELDS[kind];
  return (
    <div className="flex flex-col gap-4" onChange={onChange}>
      <div className="rounded-row bg-neutral px-4 py-3">
        <p className="whitespace-pre-line">
          {[draft.text, draft.phone].filter(Boolean).join("\n") || texts.list.noText}
        </p>
        <DraftFiles files={draft.files} />
      </div>
      {isBroken && (
        <div className="flex flex-col gap-2">
          <p>{finish.noCases}</p>
          <LoadProblem question={choices} />
        </div>
      )}
      <ChoiceField
        // Wybór, który doszedł po ponownym wczytaniu, ma się pokazać jako pierwszy.
        key={kinds.join()}
        label={finish.what}
        name="kind"
        options={kinds.map((value) => ({ value, label: finish.kinds[value] }))}
        start={kind}
        onChange={setChosen}
      />
      {losesText(draft, kind) && <p className="text-small text-ink-muted">{finish.loses}</p>}
      <Fields draft={draft} processes={processes} written={written} mistake={mistake} />
    </div>
  );
}
