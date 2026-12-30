import { type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { ManyField } from "@/features/forms/components/ManyField";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { readerOf, readMany } from "@/features/forms/lib/read";
import { ApiProblem } from "@/shared/api/problem";
import { Button } from "@/shared/ui/Button";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Dialog } from "@/shared/ui/Dialog";

import type { CaseRow, GateRule, Process } from "../api";
import type { Asked, Move } from "../hooks/useMove";
import { nameOf } from "../lib/cases";
import { CONFIRMED, texts } from "../texts";

interface Props {
  asked: Asked;
  /** Sprawa z odświeżonej listy. Pusta: nie ma jej już w tym widoku. */
  current: CaseRow | undefined;
  processes: Process[];
  isMoving: boolean;
  onMove: (move: Move) => void;
  onClose: () => void;
}

export function MoveDialog({ asked, current, processes, isMoving, onMove, onClose }: Props) {
  const { row, refused } = asked;
  const [chosen, setChosen] = useState(refused?.stage.id ?? "");
  const all =
    processes.find((process) => process.stages.some(({ id }) => id === row.stage_id))?.stages ?? [];
  const stages = all.filter(({ id }) => id !== (current ?? row).stage_id);
  const stage = stages.find(({ id }) => id === chosen);
  // Odmowa dotyczy etapu, o który ktoś prosił; przy innym nie wiadomo, czego brakuje.
  const refusal = refused?.stage.id === chosen ? refused : undefined;
  const missing = refusal?.error instanceof ApiProblem ? refusal.error.missing : [];
  const rules = new Set(missing.map(({ rule }) => rule));
  const byPeople = new Map(
    all.flatMap(({ gates }) =>
      gates
        .filter((gate) => gate.is_confirmed_by_person)
        .map(({ rule, message }) => [rule, CONFIRMED[rule] ?? message] as const),
    ),
  );
  const toDo = missing.filter(({ rule }) => !byPeople.has(rule as GateRule));
  // why: odmowa niczego nie zapisuje, więc to, co już potwierdzono, idzie z następną próbą.
  const said = refusal?.confirmed ?? [];
  const toConfirm = [...byPeople]
    .filter(([rule]) => rules.has(rule) || said.includes(rule))
    .map(([value, label]) => ({ value, label }));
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
          if (stage && current && !isMoving)
            onMove({
              row: current,
              stage,
              confirmed: readMany<GateRule>(readerOf(event.currentTarget), "confirmed"),
            });
        }}
      >
        <ChoiceGroup
          label={texts.move.stage}
          options={stages.map(({ id, name }) => ({ value: id, label: name }))}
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
            key={toConfirm.map(({ value }) => value).join()}
            label={texts.move.confirm}
            name="confirmed"
            options={toConfirm}
            start={said}
          />
        )}
        {refusal && missing.length === 0 && (
          <ErrorNote error={refusal.error} advice={adviceFromServer} />
        )}
        {!current && <p role="status">{texts.move.gone}</p>}
        <Button type="submit" busy={isMoving} disabled={!stage || !current}>
          {texts.move.submit}
        </Button>
      </form>
    </Dialog>
  );
}
