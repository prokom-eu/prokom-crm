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

/** Te same sprawy na dwa sposoby. */
export function CaseViews({ view, rows, processes, canEdit }: Props) {
  const { asked, ask, move, isMoving, placed } = useMove();
  const shown = placed(rows);
  const open = (row: CaseRow) => {
    ask({ row });
  };
  return (
    <>
      {view === "list" ? (
        <Card>
          <CasesTable rows={shown} processes={processes} canEdit={canEdit} onMove={open} />
        </Card>
      ) : (
        boardsOf(processes, shown).map((board) => (
          <CaseBoard
            key={board.name}
            board={board}
            canEdit={canEdit}
            onMove={open}
            onDrop={(row, stage) => {
              move({ row, stage, confirmed: [] });
            }}
          />
        ))
      )}
      {asked && (
        <MoveDialog
          key={asked.row.id}
          // Po odświeżeniu listy następna próba idzie z aktualną wersją sprawy.
          asked={{ ...asked, row: rows.find(({ id }) => id === asked.row.id) ?? asked.row }}
          processes={processes}
          isMoving={isMoving}
          onMove={move}
          onClose={() => {
            ask(null);
          }}
        />
      )}
    </>
  );
}
