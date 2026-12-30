"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { CaseWork } from "@/features/tasks/components/CaseWork";
import { Comments } from "@/features/tasks/components/Comments";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate } from "@/shared/format";
import { LINES } from "@/shared/lines";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { type Case, fetchCase } from "../api";
import { cardTexts } from "../cardTexts";
import { useChoices } from "../hooks/useCaseSearch";
import { useMove } from "../hooks/useMove";
import { CASES_EDIT } from "../permissions";
import { AboutCase } from "./AboutCase";
import { ClosedCase } from "./ClosedCase";
import { CloseCase } from "./CloseCase";
import { MoveDialog } from "./MoveDialog";
import { NextStep } from "./NextStep";
import { StageBar } from "./StageBar";

export function CaseScreen({ id }: { id: string }) {
  const { data: me } = useMe();
  const question = useQuery({ queryKey: queryKeys.caseOne(id), queryFn: () => fetchCase(id) });
  if (isRefused(question.error)) return <MissingScreen />;
  return (
    <main className="flex min-w-0 flex-col gap-5 px-4 py-5 tablet:px-5">
      <div>
        <Button asChild tone="quiet" size="inRow">
          <Link href="/sprawy">
            <ArrowLeft aria-hidden className="size-4.5" />
            {cardTexts.back}
          </Link>
        </Button>
      </div>
      {question.isPending && <Skeleton label={cardTexts.loading} lines={6} />}
      {question.isError && !question.data && <LoadProblem question={question} />}
      {question.data && (
        <CaseCard card={question.data} mayEdit={me?.permissions.includes(CASES_EDIT) ?? false} />
      )}
    </main>
  );
}

function CaseCard({ card, mayEdit }: { card: Case; mayEdit: boolean }) {
  const { row, description, reported_at } = card;
  const choices = useChoices();
  const { asked, ask, move, isMoving, placed } = useMove();
  // Zamkniętą sprawę można tylko czytać albo otworzyć ponownie.
  const isOpen = row.state === "OPEN";
  const isLed = isOpen && row.owner_id !== null;
  const processes = choices.data?.processes ?? [];
  const process = processes.find(({ stages }) => stages.some(({ id }) => id === row.stage_id));
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading
          title={row.title}
          lead={cardTexts.lead(LINES[row.line], row.number, formatDate(reported_at))}
        />
        {mayEdit && isLed && choices.data && <CloseCase row={row} reasons={choices.data.reasons} />}
      </div>
      {choices.isError && <LoadProblem question={choices} />}
      {process && (
        <StageBar
          row={placed([row])[0] ?? row}
          process={process}
          canMove={mayEdit && isLed && !isMoving(row)}
          onMove={(stage) => {
            move({ row, stage, confirmed: [] });
          }}
        />
      )}
      <div className="grid items-start gap-4.5 desktop:grid-cols-[2fr_1fr]">
        <div className="flex min-w-0 flex-col gap-4.5">
          {isOpen ? (
            <NextStep row={row} canEdit={mayEdit} />
          ) : (
            <ClosedCase card={card} canEdit={mayEdit} />
          )}
          <Card>
            <h2 className="text-heading font-bold">{cardTexts.need.title}</h2>
            <p className="mt-1.5 whitespace-pre-line text-ink-muted">
              {description || cardTexts.need.none}
            </p>
          </Card>
          <Comments row={row} />
        </div>
        <div className="flex min-w-0 flex-col gap-4.5">
          <AboutCase card={card} canEdit={mayEdit && isOpen} />
          <CaseWork row={row} />
        </div>
      </div>
      {asked && (
        <MoveDialog
          asked={asked}
          current={row}
          processes={processes}
          isMoving={isMoving(row)}
          onMove={move}
          onClose={() => {
            ask(null);
          }}
        />
      )}
    </>
  );
}
