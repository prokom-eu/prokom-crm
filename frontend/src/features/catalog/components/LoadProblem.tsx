import type { UseQueryResult } from "@tanstack/react-query";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { Button } from "@/shared/ui/Button";

import { texts } from "../texts";

type Question = Pick<UseQueryResult, "error" | "isFetching" | "refetch">;

/** Nie udało się wczytać: co się stało i przycisk, który próbuje jeszcze raz. */
export function LoadProblem({ question }: { question: Question }) {
  return (
    <div className="flex flex-col items-start gap-3">
      <ErrorNote error={question.error} />
      <Button
        tone="neutral"
        busy={question.isFetching}
        onClick={() => {
          void question.refetch();
        }}
      >
        {texts.priceList.retry}
      </Button>
    </div>
  );
}
