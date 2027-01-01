"use client";

import { NoOffer } from "@/features/strefa/offer/components/NoOffer";

/** Awaria strony klienta: telefon do firmy zamiast gołego błędu. Pusty adres otwiera tę samą. */
export default function PortalError() {
  return <NoOffer answer={{ kind: "down" }} address="" />;
}
