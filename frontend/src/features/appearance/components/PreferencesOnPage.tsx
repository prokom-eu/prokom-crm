"use client";

import { useEffect } from "react";

import { usePreferences } from "../hooks/usePreferences";
import { applyToPage, colorBrowserBar } from "../lib/htmlAttributes";

/** Trzyma znacznik strony w zgodzie z ustawieniami. Pierwszy raz wpisuje je serwer. */
export function PreferencesOnPage() {
  const preferences = usePreferences();
  // why: bez listy zależności; ustawienia składają się na nowo przy każdym odmalowaniu.
  useEffect(() => {
    applyToPage(document.documentElement, preferences);
    colorBrowserBar();
  });
  useEffect(() => {
    const dark = window.matchMedia("(prefers-color-scheme: dark)");
    dark.addEventListener("change", colorBrowserBar);
    return () => {
      dark.removeEventListener("change", colorBrowserBar);
    };
  }, []);
  return null;
}
