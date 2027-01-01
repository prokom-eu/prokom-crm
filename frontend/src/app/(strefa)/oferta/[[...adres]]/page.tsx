import type { Metadata } from "next";

import { NoOffer } from "@/features/strefa/offer/components/NoOffer";
import { OfferPage } from "@/features/strefa/offer/components/OfferPage";
import { readOffer } from "@/features/strefa/offer/server";
import { texts } from "@/features/strefa/offer/texts";

// Bez numeru i nazwy: tytuł zostaje w historii przeglądarki.
export const metadata: Metadata = { title: texts.title };

export default async function OfferLinkPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const answer = await readOffer(token);
  if (answer.kind === "offer") return <OfferPage offer={answer.offer} />;
  return <NoOffer answer={answer} address={`/oferta/${token}`} />;
}
