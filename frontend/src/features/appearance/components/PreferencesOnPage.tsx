"use client";

import { useEffect } from "react";

import { usePreferences } from "../hooks/usePreferences";
import { applyToPage } from "../lib/htmlAttributes";

/** Trzyma znacznik strony w zgodzie z ustawieniami. Pierwszy raz wpisuje je serwer. */
export function PreferencesOnPage() {
  const preferences = usePreferences();
  // why: bez listy zależności; ustawienia składają się na nowo przy każdym odmalowaniu.
  useEffect(() => {
    applyToPage(document.documentElement, preferences);
  });
  return null;
}
