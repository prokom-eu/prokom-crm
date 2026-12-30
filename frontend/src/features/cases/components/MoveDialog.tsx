import { type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { ManyField } from "@/features/forms/components/ManyField";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { readerOf, readMany } from "@/features/forms/lib/read";
import { ApiProblem } from "@/shared/api/problem";
import { Button } from "@/shared/ui/Button";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Dialog } from "@/shared/ui/Dialog";

import type { GateRule, Process } from "../api";
import type { Asked, Move } from "../hooks/useMove";
import { nameOf } from "../lib/cases";
import { CONFIRMED, texts } from "../texts";

interface Props {
  asked: Asked;
  processes: Process[];
  isMoving: boolean;
  onMove: (move: Move) => void;
  onClose: () => void;
}

export function MoveDialog({ asked, processes, isMoving, onMove, onClose }: Props) {
  const { row, error } = asked;
  const [chosen, setChosen] = useState(asked.stage?.id ?? "");
  const stages =
    processes.find((process) => process.stages.some(({ id }) => id === row.stage_id))?.stages ?? [];
  const stage = stages.find(({ id }) => id === chosen);
  // Odmowa dotyczy etapu, o który ktoś prosił; przy innym nie wiadomo, czego brakuje.
  const refusal = asked.stage?.id === chosen ? error : undefined;
  const missing = refusal instanceof ApiProblem ? refusal.missing : [];
  const saidByPeople = new Set<string>(
    stages.flatMap(({ gates }) =>
      gates.filter((gate) => gate.is_confirmed_by_person).map(({ rule }) => rule),
    ),
  );
  const toDo = missing.filter(({ rule }) => !saidByPeople.has(rule));
  const toConfirm = missing.map(({ rule }) => rule).filter((rule) => saidByPeople.has(rule));
  return (
    <Dialog
      open
      onOpenChange={() => {
        if (!isMoving) onClose();
      }}
      title={texts.move.title}
      text={nameOf(row)}
    >
      <form
        className="flex flex-col gap-4"
        onSubmit={(event: SubmitEvent<HTMLFormElement>) => {
          event.preventDefault();
          if (stage && !isMoving)
            onMove({
              row,
              stage,
              confirmed: readMany<GateRule>(readerOf(event.currentTarget), "confirmed"),
            });
        }}
      >
        <ChoiceGroup
          label={texts.move.stage}
          options={stages
            .filter(({ id }) => id !== row.stage_id)
            .map(({ id, name }) => ({ value: id, label: name }))}
          value={chosen}
          onChange={setChosen}
        />
        {toDo.length > 0 && (
          <div role="alert" className="rounded-field bg-warn-bg px-4 py-3 text-warn-text">
            <p className="font-name">{texts.move.missing}</p>
            <ul className="mt-1 list-disc pl-5">
              {toDo.map(({ rule, message }) => (
                <li key={rule}>{message}</li>
              ))}
            </ul>
          </div>
        )}
        {toConfirm.length > 0 && (
          <ManyField
            key={toConfirm.join()}
            label={texts.move.confirm}
            name="confirmed"
            options={toConfirm.map((rule) => ({ value: rule, label: CONFIRMED[rule as GateRule] }))}
            start={[]}
          />
        )}
        {refusal && missing.length === 0 && <ErrorNote error={refusal} advice={adviceFromServer} />}
        <Button type="submit" busy={isMoving} disabled={!stage}>
          {texts.move.submit}
        </Button>
      </form>
    </Dialog>
  );
}
