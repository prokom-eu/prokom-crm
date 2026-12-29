import type { CSSProperties } from "react";

import type { Preferences } from "./preferences";

type MenuWidth = CSSProperties & Record<"--menu-width", string>;

/** Atrybuty `<html>`, z których `tokens.css` i menu składają osobisty wygląd. */
export function htmlAttributes(preferences: Preferences) {
  return {
    "data-theme": preferences.theme,
    "data-palette": preferences.palette,
    "data-text": preferences.text_size,
    "data-menu": preferences.menu_collapsed ? "collapsed" : "open",
    style: { "--menu-width": `${String(preferences.menu_width)}px` } as MenuWidth,
  };
}

/** To samo w otwartej stronie, żeby zmianę było widać od razu. */
export function applyToPage(page: HTMLElement, preferences: Preferences) {
  const { style, ...attributes } = htmlAttributes(preferences);
  for (const [name, value] of Object.entries(attributes)) page.setAttribute(name, value);
  page.style.setProperty("--menu-width", style["--menu-width"]);
}

/** Pasek przeglądarki na telefonie ma kolor strony. Czytamy go z tokenów, a nie wpisujemy drugi raz. */
export function colorBrowserBar() {
  const color = getComputedStyle(document.body).backgroundColor;
  const known = document.querySelector<HTMLMetaElement>("meta[name=theme-color]");
  const meta = known ?? document.head.appendChild(document.createElement("meta"));
  meta.name = "theme-color";
  meta.content = color;
}
