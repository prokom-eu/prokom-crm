import { useMemo, useState } from "react";

import { MoveDialog } from "@/features/cases/components/MoveDialog";
import { ChangeNextStep } from "@/features/cases/components/NextStep";
import { useChoices } from "@/features/cases/hooks/useCaseSearch";
import { type Movable, useMove } from "@/features/cases/hooks/useMove";

import type { DayItem } from "../api";

export type CaseWork = ReturnType<typeof useCaseWork>;

/** Etap i następny krok sprawy. Okna żyją nad kolejką, bo rzecz może w tym czasie z niej zejść. */
export function useCaseWork(items: DayItem[]) {
  const choices = useChoices();
  const { asked, ask, move, isMoving } = useMove();
  const [stepOf, setStepOf] = useState<DayItem>();
  const processes = choices.data?.processes ?? [];

  /** Etap po obecnym. Ostatni nie ma następnego: sprawę zamyka się na jej karcie. */
  const nextStage = ({ progress }: DayItem) => {
    const stages = processes.flatMap((process) => {
      const at = process.stages.findIndex(({ id }) => id === progress?.stage_id);
      return at < 0 ? [] : process.stages.slice(at + 1, at + 2);
    });
    return stages[0];
  };
  const forward = (item: DayItem) => {
    const [row, stage] = [movable(item), nextStage(item)];
    if (row && stage) move({ row, stage, confirmed: [] });
  };
  const current = items.find(({ id }) => id === asked?.row.id);
  // why: okno po nowym obiekcie poznaje, że są świeże dane do wczytania.
  const stepItem = items.find(({ id }) => id === stepOf?.id) ?? stepOf;
  const step = useMemo(() => stepItem && stepRow(stepItem), [stepItem]);
  const dialog = (
    <>
      {asked && (
        <MoveDialog
          asked={asked}
          current={current && movable(current)}
          processes={processes}
          isMoving={isMoving(asked.row)}
          onMove={move}
          onClose={() => {
            ask(null);
          }}
        />
      )}
      {stepOf && step && (
        <ChangeNextStep
          key={step.id}
          row={step}
          onClose={() => {
            setStepOf(undefined);
          }}
        />
      )}
    </>
  );
  return { choices, nextStage, forward, isMoving, changeStep: setStepOf, dialog };
}

const movable = ({ id, title, customer, progress }: DayItem): Movable | undefined =>
  progress
    ? { id, title, customer, version: progress.version, stage_id: progress.stage_id }
    : undefined;

const stepRow = ({ id, progress, step, until }: DayItem) =>
  progress && { id, version: progress.version, next_step: step, next_step_at: until };
