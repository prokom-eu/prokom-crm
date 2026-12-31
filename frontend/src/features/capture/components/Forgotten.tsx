import { useQuery } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { queryKeys } from "@/shared/api/queryKeys";

import { fetchForgotten } from "../api";
import { CAPTURE_OVERSEE } from "../permissions";
import { texts } from "../texts";
import { DraftActions } from "./DraftActions";
import { DraftCard } from "./DraftCard";

const { list } = texts;

/** Dla właściciela systemu: cudze szkice, których nikt nie dokończył od trzech dni. */
export function Forgotten() {
  const { data: me } = useMe();
  const forgotten = useQuery({
    queryKey: queryKeys.draftsForgotten,
    queryFn: fetchForgotten,
    enabled: me?.permissions.includes(CAPTURE_OVERSEE) ?? false,
  });
  if (forgotten.isError && !forgotten.data) return <LoadProblem question={forgotten} />;
  // Własne ma już wyżej, na swojej liście.
  const others = forgotten.data?.drafts.filter(({ holder_id }) => holder_id !== me?.id) ?? [];
  if (others.length === 0) return null;
  return (
    <section className="flex flex-col gap-4.5">
      <h2 className="text-title font-bold tracking-tight">{list.forgotten}</h2>
      <ul aria-label={list.forgotten} className="grid items-start gap-4.5 desktop:grid-cols-2">
        {others.map((draft) => (
          <DraftCard key={draft.id} draft={draft}>
            <p className="text-small text-ink-muted">{list.holder(draft.holder_name)}</p>
            <DraftActions draft={draft} />
          </DraftCard>
        ))}
      </ul>
      {forgotten.data?.has_more && <p>{list.notAll}</p>}
    </section>
  );
}
