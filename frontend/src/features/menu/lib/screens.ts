import type { components } from "@/shared/api/schema";

import { texts } from "../texts";

export type Menu = components["schemas"]["Menu"];
export type Area = components["schemas"]["MenuArea"];
export type AreaCode = Area["code"];

export interface Screen {
  path: string;
  label: string;
  /** Bez obszaru są tylko start i ekrany własnego konta. */
  area?: Pick<Area, "code" | "name">;
}

export const START: Screen = { path: "/", label: texts.start };
/** Ekran „Dziś” zastępuje start temu, kto go ma. */
const TODAY = "/dzis";
/** Własne konto ma każdy, więc nie zależy od modułów ani praw. */
export const OWN_SCREENS: Screen[] = [
  { path: "/konto", label: texts.account },
  { path: "/wyglad", label: texts.appearance },
];

/** Ekrany modułów, w kolejności z API. */
export function moduleScreens(menu: Menu | undefined): Screen[] {
  return (menu?.areas ?? []).flatMap(({ code, name, items }) =>
    items.map(({ path, label }) => ({ path, label, area: { code, name } })),
  );
}

/** Od czego ta osoba zaczyna dzień. */
export const homeOf = (menu: Menu | undefined): Screen =>
  moduleScreens(menu).find(({ path }) => path === TODAY) ?? START;

export function screensOf(menu: Menu | undefined): Screen[] {
  const modules = moduleScreens(menu);
  return [...(modules.includes(homeOf(menu)) ? [] : [START]), ...modules, ...OWN_SCREENS];
}

/** Czy osoba jest na tym ekranie albo w jego głębi, np. na karcie klienta z listy. */
export function isAt(path: string, pathname: string): boolean {
  return pathname === path || (path !== START.path && pathname.startsWith(`${path}/`));
}

export function areaAt(menu: Menu | undefined, pathname: string): Area | undefined {
  return menu?.areas.find(({ items }) => items.some(({ path }) => isAt(path, pathname)));
}
