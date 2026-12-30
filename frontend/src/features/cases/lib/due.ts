import { formatWhen } from "@/shared/format";
import type { StatusBadge } from "@/shared/ui/StatusBadge";

import { texts } from "../texts";

export interface Due {
  tone: Parameters<typeof StatusBadge>[0]["tone"];
  text: string;
}

/** Termin słowem i kolorem: spóźniony, dzisiejszy albo późniejszy. */
export function dueAt(at: string, now = new Date()): Due {
  const when = formatWhen(at, now);
  if (Date.parse(at) <= now.getTime()) return { tone: "danger", text: texts.late(when) };
  return { tone: when.startsWith("dziś") ? "warn" : "neutral", text: when };
}
