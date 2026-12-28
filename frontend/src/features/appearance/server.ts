import { askApi } from "@/shared/api/server";

import { type Preferences, USUAL_LOOK } from "./lib/preferences";

/** Wygląd osoby, która otwiera stronę. Kłopot z API nie może zabrać jej całej strony. */
export async function readPreferences(): Promise<Preferences> {
  const answer = askApi("/api/v1/me/preferences");
  try {
    const response = await answer;
    return response?.ok ? ((await response.json()) as Preferences) : USUAL_LOOK;
  } catch (error) {
    if (error instanceof Error && error.message.startsWith("API_INTERNAL_ORIGIN")) throw error;
    return USUAL_LOOK;
  }
}
