"use client";

import { useMenu } from "@/features/menu/hooks/useMenu";
import { Button } from "@/shared/ui/Button";

import { texts } from "../texts";

/**
 * Pokazuje się tylko wtedy, gdy nie ma czego pokazać. Nieudane odświeżenie zostawia stare menu.
 * Ma być zamontowany stale: pojawiając się po błędzie, sam ponawiałby pytanie w kółko.
 */
export function MenuFailed() {
  const { data: menu, isError, isFetching, refetch } = useMenu();
  if (menu || !isError) return null;
  return (
    <div role="alert" className="flex flex-col items-start gap-3">
      <p>{texts.menu.failed}</p>
      <Button
        tone="neutral"
        busy={isFetching}
        onClick={() => {
          void refetch();
        }}
      >
        {texts.menu.retry}
      </Button>
    </div>
  );
}
