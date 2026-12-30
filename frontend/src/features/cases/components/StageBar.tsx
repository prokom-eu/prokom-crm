import { Check } from "lucide-react";

import type { CaseRow, Process } from "../api";
import { cardTexts } from "../cardTexts";

interface Props {
  row: CaseRow;
  process: Process;
  canMove: boolean;
  isMoving: boolean;
  onMove: (stage: Process["stages"][number]) => void;
}

const SHAPE =
  "flex min-h-11 w-full items-center justify-center gap-1.5 rounded-field px-3 py-1.5 text-label font-name";

/** Droga sprawy. Kliknięcie etapu robi to samo co przeciągnięcie na tablicy. */
export function StageBar({ row, process, canMove, isMoving, onMove }: Props) {
  const now = process.stages.findIndex(({ id }) => id === row.stage_id);
  const lookOf = (index: number) => {
    if (index === now) return `${SHAPE} bg-primary text-on-primary`;
    return `${SHAPE} ${index < now ? "bg-primary-soft text-primary-text" : "bg-neutral"}`;
  };
  return (
    <ol aria-label={cardTexts.stages} className="flex flex-wrap gap-2">
      {process.stages.map((stage, index) => {
        const content = (
          <>
            {index < now && <Check aria-hidden className="size-4 shrink-0" />}
            {stage.name}
            {index < now && <span className="sr-only">, {cardTexts.passed}</span>}
          </>
        );
        const isIdle = isMoving || index === now;
        return (
          <li
            key={stage.id}
            aria-current={index === now ? "step" : undefined}
            className="flex-auto"
          >
            {canMove ? (
              <button
                type="button"
                // why: przycisk zostaje także na obecnym etapie, bo znikając, zabrałby fokus.
                aria-disabled={isIdle}
                className={`press ${lookOf(index)}`}
                onClick={() => {
                  if (!isIdle) onMove(stage);
                }}
              >
                {content}
              </button>
            ) : (
              <span className={lookOf(index)}>{content}</span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
