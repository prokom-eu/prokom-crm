"use client";

import { useQuery } from "@tanstack/react-query";

import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchDrafts } from "../api";
import { texts } from "../texts";
import { DraftActions } from "./DraftActions";
import { DraftCard } from "./DraftCard";
import { useDraftDialog } from "./DraftDialog";
import { FoundDraft, useFoundDraft } from "./FoundDraft";
import { Forgotten, useForgotten } from "./Forgotten";
import { ReminderHour } from "./ReminderHour";
import { WaitingCards } from "./WaitingCards";

const { list } = texts;

/** Lista „Do uzupełnienia”: moje szkice i to, co jeszcze nie wyszło z tego urządzenia. */
export function DraftsScreen() {
  const drafts = useQuery({ queryKey: queryKeys.drafts, queryFn: () => fetchDrafts() });
  const forgotten = useForgotten();
  const found = useFoundDraft();
  const rows = drafts.data?.drafts.filter(({ id }) => id !== found.id);
  const { ask, dialog } = useDraftDialog([
    ...(found.draft ? [found.draft] : []),
    ...(rows ?? []),
    ...(forgotten.data?.drafts ?? []),
  ]);
  if (isRefused(drafts.error)) return <MissingScreen />;
  return (
    <main className="flex min-w-0 flex-col gap-5 px-4 py-5 tablet:px-5">
      <ScreenHeading title={list.title} lead={list.lead} />
      <FoundDraft found={found} ask={ask} />
      <WaitingCards />
      {drafts.isPending && <Skeleton label={list.loading} lines={6} />}
      {drafts.isError && !rows && <LoadProblem question={drafts} />}
      {drafts.data?.drafts.length === 0 && (
        <Card>
          <p className="text-ink-muted">{list.none}</p>
        </Card>
      )}
      {rows && rows.length > 0 && (
        <ul aria-label={list.title} className="grid items-start gap-4.5 desktop:grid-cols-2">
          {rows.map((draft) => (
            <DraftCard key={draft.id} draft={draft}>
              <DraftActions draft={draft} ask={ask} />
            </DraftCard>
          ))}
        </ul>
      )}
      {drafts.data?.has_more && <p>{list.notAll}</p>}
      <Forgotten forgotten={forgotten} except={found.id} ask={ask} />
      <ReminderHour />
      {dialog}
    </main>
  );
}
