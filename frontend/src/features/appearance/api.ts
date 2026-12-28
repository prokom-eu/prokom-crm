import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";

import type { PreferencesChange } from "./lib/preferences";

export const fetchPreferences = () => answerOf(api.GET("/api/v1/me/preferences"));

export const savePreferences = (body: PreferencesChange) =>
  answerOf(api.PUT("/api/v1/me/preferences", { body }));
