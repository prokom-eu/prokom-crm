import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { Day } from "../api";
import { texts } from "../texts";

const { reaction: words } = texts;

/** Zawsze na ekranie i bez zamykania: ilu klientów czeka za długo (docs/06 §5). */
export function ReactionStrip({ reaction }: Pick<Day, "reaction">) {
  const found = (["answers", "promises", "drafts"] as const).filter((what) => reaction[what] > 0);
  return (
    <section
      aria-label={words.title}
      className="surface-card flex min-w-0 flex-wrap items-center gap-x-4 gap-y-2 rounded-card px-5.5 py-3"
    >
      <h2 className="text-label font-bold">{words.title}</h2>
      {found.map((what) => (
        <StatusBadge key={what} tone="danger">
          {words[what](reaction[what])}
        </StatusBadge>
      ))}
      {found.length === 0 && <StatusBadge tone="ok">{words.none}</StatusBadge>}
    </section>
  );
}
