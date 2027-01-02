import { Mail } from "lucide-react";

import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import type { Offer } from "../lib/answer";
import { texts } from "../texts";
import { CallButton } from "./CallButton";

/** Co dalej i z kim. Telefon jest zawsze, także gdy oferta nie mówi, jak zamówić. */
export function OfferContact({ offer }: { offer: Offer }) {
  const { company, issuer_name: issuer } = offer;
  return (
    <Card className="flex flex-col gap-4">
      {offer.has_how_to_order && !offer.is_accepted && (
        <div>
          <h2 className="text-heading font-bold">{texts.howToOrder}</h2>
          <p className="mt-1 text-ink-muted">{texts.howToOrderText(offer.number)}</p>
        </div>
      )}
      {issuer && (
        <div className="flex items-center gap-3">
          <span
            aria-hidden
            className="flex size-11.5 shrink-0 items-center justify-center rounded-pill bg-primary-soft text-lead font-bold text-primary-text"
          >
            {issuer.charAt(0)}
          </span>
          <p className="min-w-0">
            <span className="block text-small text-ink-muted">{texts.issuer}</span>
            <b className="font-name">{issuer}</b>
          </p>
        </div>
      )}
      <div className="flex flex-wrap gap-2.5">
        <CallButton phone={company.phone} />
        {company.email && (
          <Button asChild tone="neutral">
            <a href={`mailto:${company.email}`}>
              <Mail aria-hidden className="size-5 shrink-0" />
              {texts.write}
            </a>
          </Button>
        )}
      </div>
    </Card>
  );
}
