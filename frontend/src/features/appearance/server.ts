import { unstable_rethrow } from "next/navigation";

import { askApi, MissingApiAddress } from "@/shared/api/server";

import { isPreferences, type Preferences, USUAL_LOOK } from "./lib/preferences";

/**
 * Wygląd osoby, która otwiera stronę. `null` to „nie wiem”: kłopot z API nie zabiera całej strony,
 * a przeglądarka dopyta sama.
 */
export async function readPreferences(): Promise<Preferences | null> {
  try {
    const response = await askApi("/api/v1/me/preferences");
    if (response === null || response.status === 401) return USUAL_LOOK;
    const answer: unknown = response.ok ? await response.json() : null;
    return isPreferences(answer) ? answer : null;
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof MissingApiAddress) throw error;
    return null;
  }
}
