import { Card } from "@/shared/ui/Card";

import type { CaseRow, Process } from "../api";
import { useMove } from "../hooks/useMove";
import { boardsOf, type Filters } from "../lib/cases";
import { CaseBoard } from "./CaseBoard";
import { CasesTable } from "./CasesTable";
import { MoveDialog } from "./MoveDialog";

interface Props {
  view: Filters["view"];
  rows: CaseRow[];
  processes: Process[];
  canEdit: boolean;
}

/** Te same sprawy na dwa sposoby. Zostaje przy pustej liście, bo okno może właśnie mówić, dlaczego. */
export function CaseViews({ view, rows, processes, canEdit }: Props) {
  const { asked, ask, move, isMoving, placed } = useMove();
  const shown = placed(rows);
  const open = (row: CaseRow) => {
    ask({ row });
  };
  return (
    <>
      {rows.length > 0 && view === "list" && (
        <Card>
          <CasesTable
            rows={shown}
            processes={processes}
            canEdit={canEdit}
            isMoving={isMoving}
            onMove={open}
          />
        </Card>
      )}
      {view === "board" &&
        boardsOf(processes, shown).map((board) => (
          <CaseBoard
            key={board.name}
            board={board}
            canEdit={canEdit}
            isMoving={isMoving}
            onMove={open}
            onDrop={(row, stage) => {
              move({ row, stage, confirmed: [] });
            }}
          />
        ))}
      {asked && (
        <MoveDialog
          key={asked.row.id}
          asked={asked}
          // Po odświeżeniu listy następna próba idzie z aktualną wersją sprawy.
          current={rows.find(({ id }) => id === asked.row.id)}
          processes={processes}
          isMoving={isMoving(asked.row)}
          onMove={move}
          onClose={() => {
            ask(null);
          }}
        />
      )}
    </>
  );
}
