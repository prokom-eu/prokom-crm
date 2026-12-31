import { useMutation, useMutationState, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { isOutdated } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { useToast } from "@/shared/ui/Toast";

import { type CaseRow, changeStage, type GateRule } from "../api";
import { texts } from "../texts";

/** Tyle o sprawie wystarczy, żeby zmienić jej etap. */
export type Movable = Pick<CaseRow, "id" | "version" | "stage_id" | "customer" | "title">;

export interface Move {
  row: Movable;
  stage: { id: string; name: string };
  confirmed: GateRule[];
}
/** Otwarte okno zmiany etapu. `refused`: poprzednia próba i dlaczego się nie udała. */
export interface Asked {
  row: Movable;
  refused?: Move & { error: Error };
}
const MOVING = [...queryKeys.cases, "move"];

/** Zmiana etapu przeciągnięciem i z okna. Odmowa zawsze otwiera okno i mówi, czego brakuje. */
export function useMove() {
  const client = useQueryClient();
  const toast = useToast();
  const [asked, setAsked] = useState<Asked | null>(null);
  const { mutate } = useMutation({
    mutationKey: MOVING,
    mutationFn: ({ row, stage, confirmed }: Move) =>
      changeStage(row.id, { version: row.version, stage_id: stage.id, confirmed }),
    onSuccess: async (_answer, { row, stage }) => {
      // why: do końca odświeżania karta stoi w nowej kolumnie, więc nie skacze tam i z powrotem.
      await client.invalidateQueries({ queryKey: queryKeys.cases });
      setAsked((open) => (open?.row.id === row.id ? null : open));
      toast.show(texts.move.done(stage.name));
    },
    onError: (error, move) => {
      setAsked({ row: move.row, refused: { ...move, error } });
      if (isOutdated(error)) void client.invalidateQueries({ queryKey: queryKeys.cases });
    },
  });
  // Karta przechodzi od razu, a gdy serwer odmówi, sama wraca (docs/17 §5).
  const moving = useMutationState({
    filters: { mutationKey: MOVING, status: "pending" },
    select: ({ state }) => state.variables as Move,
  });
  const placed = (rows: CaseRow[]) =>
    rows.map((row) => {
      const move = moving.findLast((one) => one.row.id === row.id);
      return move ? { ...row, stage_id: move.stage.id } : row;
    });
  /** Nowa wersja sprawy przyjdzie dopiero po zapisie, więc do tego czasu karty nie wolno ruszyć. */
  const isMoving = ({ id }: Pick<Movable, "id">) => moving.some(({ row }) => row.id === id);
  return { asked, ask: setAsked, move: mutate, isMoving, placed };
}
