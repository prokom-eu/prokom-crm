import type { Read } from "@/features/forms/lib/read";
import { readMany } from "@/features/forms/lib/read";
import type { Line } from "@/shared/lines";

import { initialsOf, linesOf, personName } from "../lib/customers";
import { texts } from "../texts";

const { add, fields } = texts;

/** Karta tak, jak zobaczy ją zespół. Zmienia się w trakcie pisania. */
export function CustomerPreview({ read }: { read: Read }) {
  const name = read("name") || add.nameless;
  const person = personName({ first_name: read("first_name"), last_name: read("last_name") });
  const facts = [
    { label: fields.nip, value: read("nip") },
    { label: add.contact, value: person },
    { label: fields.lines, value: linesOf(readMany<Line>(read, "lines")) },
  ];
  return (
    <section
      aria-label={add.preview}
      className="surface-hero min-w-0 rounded-card p-6 wrap-anywhere"
    >
      <div className="flex items-center gap-4">
        <span
          aria-hidden
          className="flex size-16 shrink-0 items-center justify-center rounded-field bg-on-primary text-title font-bold text-primary-deep"
        >
          {initialsOf(name)}
        </span>
        <p className="min-w-0 text-title leading-tight font-bold">{name}</p>
      </div>
      <dl className="mt-4">
        {facts.map(({ label, value }) => (
          <div
            key={label}
            className="flex justify-between gap-4 border-t border-on-color-raised py-2.5"
          >
            <dt className="text-on-primary-muted">{label}</dt>
            <dd className="min-w-0 text-right font-name">{value || add.none}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
