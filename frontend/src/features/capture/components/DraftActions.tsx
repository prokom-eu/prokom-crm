import { Button } from "@/shared/ui/Button";

import type { Draft } from "../api";
import { useFinishChoices } from "../hooks/useFinishChoices";
import { texts } from "../texts";
import type { Ask } from "./DraftDialog";

const { actions, finish } = texts;

/** Szkic kończy się na trzy sposoby: dokończony, oddany komuś albo odrzucony z powodem. */
export function DraftActions({ draft, ask }: { draft: Draft; ask: Ask }) {
  const { kinds, choices } = useFinishChoices();
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-hairline pt-3">
      {(choices.isPending || kinds.length > 0) && (
        <Button
          // why: okno otwarte przed wczytaniem linii ukryłoby sprawę, czyli najczęstszy wybór.
          busy={choices.isPending}
          onClick={() => {
            ask("finish", draft);
          }}
        >
          {finish.open}
        </Button>
      )}
      {(["change", "hand", "reject"] as const).map((what) => (
        <Button
          key={what}
          tone="quiet"
          size="inRow"
          onClick={() => {
            ask(what, draft);
          }}
        >
          {actions[what].open}
        </Button>
      ))}
    </div>
  );
}
