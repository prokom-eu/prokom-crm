import { Button } from "@/shared/ui/Button";

import type { CaseRow } from "../api";
import { useTake } from "../hooks/useTake";
import { texts } from "../texts";

interface Props {
  row: CaseRow;
  isMoving: boolean;
  onMove: (row: CaseRow) => void;
}

/** To samo co przeciąganie, tylko przyciskiem: dla klawiatury i telefonu. */
export function CaseActions({ row, isMoving, onMove }: Props) {
  const { mutate: take, isPending } = useTake();
  if (row.state !== "OPEN") return null;
  // Etap zmienia się dopiero, gdy ktoś prowadzi sprawę.
  if (!row.owner_id)
    return (
      <Button
        size="inRow"
        tone="quiet"
        busy={isPending}
        aria-label={`${texts.take.open}: ${row.title}`}
        onClick={() => {
          take(row.id);
        }}
      >
        {texts.take.open}
      </Button>
    );
  return (
    <Button
      size="inRow"
      tone="quiet"
      busy={isMoving}
      id={`move-${row.id}`}
      aria-label={`${texts.move.open}: ${row.title}`}
      onClick={() => {
        onMove(row);
      }}
    >
      {texts.move.open}
    </Button>
  );
}
