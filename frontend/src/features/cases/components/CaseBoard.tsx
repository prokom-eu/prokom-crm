import { clsx } from "clsx";
import { useState } from "react";

import type { CaseRow } from "../api";
import type { Board, Column } from "../lib/cases";
import { BoardCard } from "./BoardCard";

interface Props {
  board: Board;
  canEdit: boolean;
  isMoving: (row: CaseRow) => boolean;
  onMove: (row: CaseRow) => void;
  onDrop: (row: CaseRow, stage: Column) => void;
}

/** Etapy jednego procesu obok siebie. Przeciągnięcie zmienia etap. */
export function CaseBoard({ board, canEdit, isMoving, onMove, onDrop }: Props) {
  const [dragged, setDragged] = useState<CaseRow | null>(null);
  const [over, setOver] = useState("");
  return (
    <div className="min-w-0">
      <h2 className="mb-2.5 text-heading font-bold">{board.name}</h2>
      <div
        role="region"
        aria-label={board.name}
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- why: przewija się w bok, a w kolumnach może nie być nic, co przyjmie fokus.
        tabIndex={0}
        className="grid snap-x auto-cols-[minmax(13.5rem,1fr)] grid-flow-col gap-3.5 overflow-x-auto pb-8"
      >
        {board.columns.map((column) => {
          const canDrop = dragged !== null && dragged.stage_id !== column.id;
          return (
            <div
              key={column.id}
              role="group"
              aria-label={column.name}
              onDragOver={(event) => {
                if (!canDrop) return;
                event.preventDefault();
                event.dataTransfer.dropEffect = "move";
                setOver(column.id);
              }}
              onDragLeave={() => {
                setOver("");
              }}
              onDrop={(event) => {
                if (!canDrop) return;
                event.preventDefault();
                setOver("");
                setDragged(null);
                onDrop(dragged, column);
              }}
              className={clsx(
                "flex min-h-40 min-w-0 snap-start flex-col gap-2.5 rounded-row p-1",
                canDrop && over === column.id && "bg-primary-soft",
              )}
            >
              <h3 className="border-b-2 border-field-line pb-2.5 text-label font-name first-letter:uppercase">
                {column.name} <span className="text-ink-muted">{column.rows.length}</span>
              </h3>
              <ul className="flex flex-col gap-2.5">
                {column.rows.map((row) => (
                  <BoardCard
                    key={row.id}
                    row={row}
                    canEdit={canEdit}
                    isMoving={isMoving(row)}
                    onMove={onMove}
                    onDrag={setDragged}
                  />
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </div>
  );
}
