import { CalendarClock } from "lucide-react";

import { formatDay, formatMoney } from "@/shared/format";

import type { Offer } from "../lib/answer";
import { texts } from "../texts";

/** Karta główna: ile to kosztuje i do kiedy oferta jest ważna. */
export function OfferTotal({ offer }: { offer: Offer }) {
  const hasChoice = offer.variants.length > 1;
  return (
    <section className="surface-hero flex flex-col gap-5 rounded-card p-6 wrap-anywhere">
      {offer.has_summary && (
        <div>
          <h2 className="text-label font-name">{hasChoice ? texts.choice : texts.total}</h2>
          <ul className="mt-1 flex flex-col gap-3">
            {offer.variants.map((variant, at) => (
              <li key={at}>
                {hasChoice && (
                  <span className="text-on-primary-muted">
                    {variant.name || texts.variant(at + 1)}
                  </span>
                )}
                <p className="text-display leading-tight font-bold tracking-tight tabular-nums">
                  {formatMoney(variant.gross)}
                </p>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="flex items-center gap-2.5 font-name">
        <CalendarClock aria-hidden className="size-5 shrink-0" />
        {texts.validUntil(formatDay(offer.valid_until))}
      </p>
    </section>
  );
}
