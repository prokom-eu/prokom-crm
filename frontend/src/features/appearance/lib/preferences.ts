import type { components } from "@/shared/api/schema";

export type Preferences = components["schemas"]["Preferences"];
export type PreferencesChange = components["schemas"]["PreferencesChange"];
type Palette = Preferences["palette"];

/** Wygląd osoby, która niczego nie wybrała, i strony przed zalogowaniem. */
export const USUAL_LOOK: Preferences = {
  theme: "system",
  palette: "forest",
  text_size: "normal",
  menu_width: 340,
  menu_collapsed: false,
};

/** Zestaw przychodzi ze swoim trybem; tryb można potem zmienić osobno (docs/17-wyglad.md §3). */
export const OWN_THEME: Record<Palette, "light" | "dark"> = {
  forest: "light",
  ocean: "light",
  dusk: "dark",
  amber: "light",
  graphite: "light",
  north: "dark",
};

export const PALETTES = Object.keys(OWN_THEME) as Palette[];
