import { Check } from "lucide-react";

import type { CaseRow, Process } from "../api";
import { cardTexts } from "../cardTexts";

interface Props {
  row: CaseRow;
  process: Process;
  canMove: boolean;
  onMove: (stage: Process["stages"][number]) => void;
}

const SHAPE =
  "flex min-h-11 w-full items-center justify-center gap-1.5 rounded-field px-3 py-1.5 text-label font-name";

/** Droga sprawy. Kliknięcie etapu robi to samo co przeciągnięcie na tablicy. */
export function StageBar({ row, process, canMove, onMove }: Props) {
  const now = process.stages.findIndex(({ id }) => id === row.stage_id);
  return (
    <ol aria-label={cardTexts.stages} className="flex flex-wrap gap-2">
      {process.stages.map((stage, index) => {
        const isPassed = index < now;
        const content = (
          <>
            {isPassed && <Check aria-hidden className="size-4 shrink-0" />}
            {stage.name}
            {isPassed && <span className="sr-only">, {cardTexts.passed}</span>}
          </>
        );
        if (index === now)
          return (
            <li key={stage.id} aria-current="step" className="flex-auto">
              <span className={`${SHAPE} bg-primary text-on-primary`}>{content}</span>
            </li>
          );
        const look = `${SHAPE} ${isPassed ? "bg-primary-soft text-primary-text" : "bg-neutral"}`;
        return (
          <li key={stage.id} className="flex-auto">
            {canMove ? (
              <button
                type="button"
                className={`press ${look}`}
                onClick={() => {
                  onMove(stage);
                }}
              >
                {content}
              </button>
            ) : (
              <span className={look}>{content}</span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
