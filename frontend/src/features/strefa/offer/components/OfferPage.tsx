import { CircleCheck, Info } from "lucide-react";

import { Card } from "@/shared/ui/Card";
import { Logo } from "@/shared/ui/Logo";

import type { Offer } from "../lib/answer";
import { texts } from "../texts";
import { OfferContact } from "./OfferContact";
import { OfferLines } from "./OfferLines";
import { OfferTotal } from "./OfferTotal";

// Barwy linii, z której jest oferta; Strefa bez nich ma barwy sklepu.
const LOOK = {
  team: { "data-palette": "forest" },
  business: { "data-brand": "business" },
  client: { "data-brand": "client" },
};

/** Oferta otwarta z linku: do czytania, bez konta i bez żadnej zmiany. */
export function OfferPage({ offer }: { offer: Offer }) {
  const notes = [
    { title: texts.cheaperWay, text: offer.cheaper_way },
    { title: texts.terms, text: offer.terms },
  ].filter((note) => note.text);
  return (
    <div {...LOOK[offer.brand]} className="surface-page min-h-dvh text-ink">
      <main className="mx-auto flex max-w-300 flex-col gap-6 px-4 py-6 tablet:px-8 tablet:py-9">
        <Logo />
        <header className="flex flex-col gap-2 wrap-anywhere">
          <h1 className="text-display leading-tight font-bold tracking-tight">
            {texts.heading(offer.number)}
          </h1>
          <p className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-lead text-ink-muted">
            {offer.buyer_name && <span>{texts.forWhom(offer.buyer_name)}</span>}
            {offer.version > 1 && (
              <span className="rounded-pill bg-primary-soft px-2.5 py-0.5 text-small font-name text-primary-text">
                {texts.version(offer.version)}
              </span>
            )}
          </p>
        </header>
        {offer.is_accepted && (
          <p className="flex gap-2.5 rounded-row bg-ok-bg px-4 py-3 font-name text-ok-text">
            <CircleCheck aria-hidden className="mt-0.5 size-5 shrink-0" />
            {texts.accepted}
          </p>
        )}
        {offer.has_newer && (
          <p className="flex gap-2.5 rounded-row bg-warn-bg px-4 py-3 font-name text-warn-text">
            <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
            {texts.newer}
          </p>
        )}
        {/* Kwota i termin są pierwsze także dla czytnika ekranu; obok pozycji stają dopiero na szerokim. */}
        <div className="grid items-start gap-5 desktop:grid-cols-[minmax(0,1fr)_22rem] desktop:grid-rows-[auto_1fr]">
          <div className="desktop:col-start-2">
            <OfferTotal offer={offer} />
          </div>
          <div className="flex min-w-0 flex-col gap-5 desktop:col-start-1 desktop:row-span-2 desktop:row-start-1">
            <Card className="flex flex-col gap-7 tablet:p-7">
              {offer.intro && <p className="text-lead whitespace-pre-wrap">{offer.intro}</p>}
              {offer.variants.map((variant, at) => (
                <OfferLines
                  key={at}
                  variant={variant}
                  name={variant.name || (offer.variants.length > 1 ? texts.variant(at + 1) : "")}
                  basis={offer.basis}
                  hasSummary={offer.has_summary}
                />
              ))}
            </Card>
            {notes.map((note) => (
              <Card key={note.title} className="tablet:p-7">
                <h2 className="text-heading font-bold">{note.title}</h2>
                <p className="mt-1.5 whitespace-pre-wrap text-ink-muted">{note.text}</p>
              </Card>
            ))}
          </div>
          <div className="desktop:sticky desktop:top-6 desktop:col-start-2">
            <OfferContact offer={offer} />
          </div>
        </div>
      </main>
    </div>
  );
}
