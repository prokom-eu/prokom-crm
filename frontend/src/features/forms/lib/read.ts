/** Odczytuje pole formularza po nazwie; pole, którego nie ma, jest puste. */
export type Read = (name: string) => string;

/** `content` to cała treść formularza: ta sama treść to ta sama czynność. */
export function readerOf(form: HTMLFormElement) {
  // why: formularz nie ma plików, a tylko one nie są tekstem.
  const entries = [...new FormData(form)].map(
    ([name, value]) => [name, typeof value === "string" ? value.trim() : ""] as const,
  );
  const values = new Map(entries);
  const read = (name: string) => values.get(name) ?? "";
  return Object.assign(read, { content: JSON.stringify(entries) });
}

/** Wartości pola `ManyField`. */
export const readMany = <Value extends string>(read: Read, name: string) =>
  read(name)
    .split(",")
    .filter((value): value is Value => value !== "");
