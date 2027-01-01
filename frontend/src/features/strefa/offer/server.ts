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
    return readAnswer(
      response.status,
      (await response.json()) as Schemas["PublicOffer"] | Schemas["Problem"],
    );
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof MissingApiAddress) throw error;
    return { kind: "down" };
  }
}
