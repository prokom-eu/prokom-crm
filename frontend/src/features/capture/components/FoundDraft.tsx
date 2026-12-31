import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";

import { queryKeys } from "@/shared/api/queryKeys";
import { isId } from "@/shared/isId";

import { fetchDraft } from "../api";
import { texts } from "../texts";
import { DraftActions } from "./DraftActions";
import { DraftCard } from "./DraftCard";
import type { Ask } from "./DraftDialog";

const { list } = texts;

/** Szkic, do którego doprowadził pasek (`?szkic=`). Może go kończyć ktoś inny. */
export function useFoundDraft() {
  const id = useSearchParams().get("szkic") ?? "";
  const found = useQuery({
    queryKey: queryKeys.draftFound(id),
    queryFn: () => fetchDraft(id),
    enabled: isId(id),
  });
  return { draft: found.data, isGone: found.isError || (id !== "" && !isId(id)) };
}

export function FoundDraft({
  draft,
  isGone,
  ask,
}: ReturnType<typeof useFoundDraft> & { ask: Ask }) {
  if (isGone || (draft && draft.state !== "OPEN")) return <p role="status">{list.gone}</p>;
  if (!draft) return null;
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
