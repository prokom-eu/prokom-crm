import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";

import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { isId } from "@/shared/isId";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchDraft } from "../api";
import { texts } from "../texts";
import { DraftActions } from "./DraftActions";
import { DraftCard } from "./DraftCard";
import type { Ask } from "./DraftDialog";

const { list } = texts;

/** Szkic, do którego doprowadził pasek (`?szkic=`). Może go kończyć ktoś inny. */
export function useFoundDraft() {
  const id = useSearchParams().get("szkic") ?? "";
  const asked = useQuery({
    queryKey: queryKeys.draftFound(id),
    queryFn: () => fetchDraft(id),
    enabled: isId(id),
  });
  const isGone = isRefused(asked.error) || (asked.data ? asked.data.state !== "OPEN" : false);
  return { id, asked, draft: isGone ? undefined : asked.data, isGone };
}

export function FoundDraft({ found, ask }: { found: ReturnType<typeof useFoundDraft>; ask: Ask }) {
  const { id, asked, draft, isGone } = found;
  if (!id) return null;
  if (isGone || !isId(id)) return <p role="status">{list.gone}</p>;
  if (!draft && asked.isError) return <LoadProblem question={asked} />;
  if (!draft) return <Skeleton label={list.foundLoading} lines={3} />;
  return (
    <section className="flex flex-col gap-4.5">
      <h2 className="text-title font-bold tracking-tight">{list.found}</h2>
      <ul aria-label={list.found}>
        <DraftCard draft={draft}>
          <p className="text-small text-ink-muted">{list.holder(draft.holder_name)}</p>
          <DraftActions draft={draft} ask={ask} />
        </DraftCard>
      </ul>
    </section>
  );
}
