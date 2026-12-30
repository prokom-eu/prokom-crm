import type { Happened } from "../api";
import { timelineTexts } from "../timelineTexts";

export const titleOf = ({ type }: Happened) => timelineTexts.events[type] ?? timelineTexts.unknown;

/** Nazwy zmienionych pól. Samych wartości dziennik nie zna. */
export function detailOf({ details }: Happened): string {
  const { data } = details;
  const fields: unknown = data && typeof data === "object" && "fields" in data ? data.fields : null;
  if (!Array.isArray(fields)) return "";
  const names = fields.map((field) => timelineTexts.fields[String(field)]).filter(Boolean);
  return names.length > 0 ? timelineTexts.changed(names.join(", ")) : "";
}
