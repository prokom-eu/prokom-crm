import { useIsMutating } from "@tanstack/react-query";

import { ActionButton } from "@/features/forms/components/ActionButton";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate, formatWhen } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { HeroCard } from "@/shared/ui/HeroCard";

import { answerCase, type Case } from "../api";
import { cardTexts } from "../cardTexts";
import { TakeCase } from "./CaseActions";
import { ChangeNextStep, ReopenCase } from "./NextStep";

const { next, closed } = cardTexts;

/** Co teraz zrobić w tej sprawie, a po zamknięciu: jak się skończyła i dlaczego. */
export function CaseHero({ card, canEdit }: { card: Case; canEdit: boolean }) {
  const { row } = card;
  // Do końca zapisu karta ma starą wersję, a krok zmieniony od niej dostałby fałszywy konflikt.
  const isSaving = useIsMutating({ mutationKey: queryKeys.cases }) > 0;
  const isOpen = row.state === "OPEN";
  const isLed = isOpen && row.owner_id !== null;
  return (
    <HeroCard
      {...wordsOf(card)}
      actions={
        canEdit && (
          <>
            {isOpen && !isLed && <TakeCase row={row} tone="onColor" size="regular" />}
            {/* why: okno zostaje, choć jego przycisk znika. Inaczej zmiana stanu sprawy przez
                kogoś innego zabrałaby je razem z wpisanym tekstem. */}
            <ChangeNextStep
              row={row}
              trigger={
                isLed && (
                  <Button tone="onColor" busy={isSaving}>
                    {next.open}
                  </Button>
                )
              }
            />
            {isLed && !row.answered_at && (
              <ActionButton
                tone="onColorQuiet"
                act={() => answerCase(row.id)}
                done={next.answered}
                refreshes={queryKeys.cases}
              >
                {next.answer}
              </ActionButton>
            )}
            <ReopenCase
              card={card}
              trigger={!isOpen && <Button tone="onColor">{closed.open}</Button>}
            />
          </>
        )
      }
    />
  );
}

function wordsOf({ row, closed_at, reason, why }: Case) {
  if (row.state !== "OPEN")
    return {
      ...(closed_at && { eyebrow: formatDate(closed_at) }),
      title: `${closed.title[row.state]}: ${reason}`,
      text: why,
    };
  if (!row.owner_id || !row.next_step_at)
    return { title: next.free, text: next.freeText(formatWhen(row.answer_by)) };
  return { eyebrow: next.eyebrow(formatWhen(row.next_step_at)), title: row.next_step };
}
