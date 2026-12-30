import { Mail, Phone } from "lucide-react";

import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { Customer } from "../api";
import { cardTexts } from "../cardTexts";
import { initialsOf, mailtoOf, personName } from "../lib/customers";
import { KINDS } from "../texts";

const ROUND =
  "surface-card press flex size-12 shrink-0 items-center justify-center rounded-pill text-primary-text";

/** Kto to jest i jak się z nim połączyć jednym dotknięciem. */
export function CustomerHeading({ customer }: { customer: Customer }) {
  const main = customer.people.find(({ is_main }) => is_main);
  const who = main ? personName(main) || customer.name : "";
  const about = main ? [personName(main), main.role].filter(Boolean).join(", ") : "";
  return (
    <header className="flex flex-wrap items-center gap-4.5">
      <span
        aria-hidden
        className="surface-hero flex size-19 shrink-0 items-center justify-center rounded-card text-title font-bold"
      >
        {initialsOf(customer.name)}
      </span>
      <div className="min-w-0 flex-1 basis-60 wrap-anywhere">
        <h1 className="text-screen leading-none font-bold">{customer.name}</h1>
        <p className="mt-2.5 text-lead text-ink-muted">
          {about || KINDS[customer.kind]}. {cardTexts.owner(customer.owner_name)}
        </p>
        {customer.state === "ARCHIVED" && (
          <div className="mt-2">
            <StatusBadge tone="neutral">{cardTexts.archived}</StatusBadge>
          </div>
        )}
      </div>
      {main && (
        <div className="flex gap-2.5">
          {main.phone && (
            <a href={`tel:${main.phone}`} aria-label={cardTexts.call(who)} className={ROUND}>
              <Phone aria-hidden className="size-5" />
            </a>
          )}
          {main.email && (
            <a href={mailtoOf(main.email)} aria-label={cardTexts.write(who)} className={ROUND}>
              <Mail aria-hidden className="size-5" />
            </a>
          )}
        </div>
      )}
    </header>
  );
}
