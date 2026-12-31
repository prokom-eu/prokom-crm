import type { ComponentProps } from "react";

import { ActionButton } from "@/features/forms/components/ActionButton";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";

import { type CaseRow, takeCase } from "../api";
import { texts } from "../texts";

interface Props {
  row: CaseRow;
  isMoving: boolean;
  onMove: (row: CaseRow) => void;
}

/** To samo co przeciąganie, tylko przyciskiem: dla klawiatury i telefonu. */
export function CaseActions({ row, isMoving, onMove }: Props) {
  if (row.state !== "OPEN") return null;
  // Etap zmienia się dopiero, gdy ktoś prowadzi sprawę.
  if (!row.owner_id) return <TakeCase row={row} tone="quiet" size="inRow" />;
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

type Look = Pick<ComponentProps<typeof Button>, "tone" | "size" | "className">;

/** „Biorę”: kto pierwszy, ten prowadzi, a drugi od razu wie, kto to. */
export const TakeCase = ({ row, ...look }: { row: Pick<CaseRow, "id" | "title"> } & Look) => (
  <ActionButton
    {...look}
    act={() => takeCase(row.id)}
    done={texts.take.done}
    refreshes={queryKeys.cases}
    advice={(error) => {
      const first = error instanceof ApiProblem && error.owner;
      return [adviceFromServer(error), first && texts.take.first(first)].filter(Boolean).join(" ");
    }}
    aria-label={`${texts.take.open}: ${row.title}`}
  >
    {texts.take.open}
  </ActionButton>
);
