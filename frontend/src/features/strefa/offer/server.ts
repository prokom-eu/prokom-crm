import { unstable_rethrow } from "next/navigation";

import { MissingApiAddress } from "@/shared/api/origin";
import { askPublicApi } from "@/shared/api/publicServer";
import type { components } from "@/shared/api/schema";

import { type OfferAnswer, readAnswer } from "./lib/answer";

type Schemas = components["schemas"];

// Tyle znaków ma każdy token. Inny nie jest linkiem, więc nie ma o co pytać.
const TOKEN = /^[\w-]{43}$/;

export async function readOffer(token: string): Promise<OfferAnswer> {
  if (!TOKEN.test(token)) return { kind: "unknown" };
  try {
    const response = await askPublicApi("/api/public/v1/offer", { "x-offer-token": token });
    const answer = readAnswer(
      response.status,
      (await response.json()) as Schemas["PublicOffer"] | Schemas["Problem"],
    );
    if (answer.kind === "down") logFailure(String(response.status));
    return answer;
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof MissingApiAddress) throw error;
    logFailure(error instanceof Error ? error.name : "unknown");
    return { kind: "down" };
  }
}

/** Bez tokenu i adresu strony, bo kto ma link, ten ma ofertę. */
function logFailure(reason: string) {
  // eslint-disable-next-line no-console -- why: klient nie widzi oferty, a to jedyny ślad dla nas.
  console.error(`offer_page_failed ${reason}`);
}
