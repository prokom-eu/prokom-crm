import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import type { DuplicatePair } from "../api";
import { duplicateTexts as texts, REASONS } from "../duplicateTexts";

export const reasonsOf = ({ reasons }: DuplicatePair) =>
  reasons.map((reason) => REASONS[reason]).join(", ");

interface Props {
  pairs: DuplicatePair[];
  onPick: (id: string) => void;
}

/** Co się stanie po połączeniu i które pary czekają. */
export function PairQueue({ pairs, onPick }: Props) {
  return (
    <div className="flex min-w-0 flex-col gap-4.5">
      <section className="surface-hero min-w-0 rounded-card p-6 wrap-anywhere">
        <h2 className="text-heading font-bold">{texts.what.title}</h2>
        <p className="mt-2 text-on-primary-muted">{texts.what.text}</p>
      </section>
      {pairs.length > 0 && (
        <Card>
          <h2 className="text-heading font-bold">{texts.queue.title}</h2>
          <ul className="mt-2">
            {pairs.map((pair) => (
              <li
                key={pair.id}
                className="flex flex-wrap items-center justify-between gap-3 border-b border-hairline py-3 last:border-0"
              >
                <div className="min-w-0 flex-1 basis-40">
                  <p className="font-name">{pair.first.name}</p>
                  <p className="text-small text-ink-muted">{reasonsOf(pair)}</p>
                </div>
                <Button
                  tone="neutral"
                  aria-label={`${texts.queue.check}: ${pair.first.name}`}
                  onClick={() => {
                    onPick(pair.id);
                  }}
                >
                  {texts.queue.check}
                </Button>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
