import { Card } from "@/shared/ui/Card";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { formatPhone } from "@/shared/format";

import type { Customer, Person } from "../api";
import { cardTexts } from "../cardTexts";
import { mailtoOf, personName } from "../lib/customers";
import { Consents } from "./Consents";
import { AddPerson, ChangePerson } from "./PersonForms";

const { people } = cardTexts;
const LINK = "inline-flex min-h-11 items-center text-primary-text underline";

interface Props {
  customer: Customer;
  canEdit: boolean;
  canWithdraw: boolean;
}

export function People({ customer, canEdit, canWithdraw }: Props) {
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <h2 className="text-heading font-bold">{people.title}</h2>
        {canEdit && <AddPerson customer={customer} />}
      </div>
      {customer.people.length === 0 && <p className="mt-1.5 text-ink-muted">{people.none}</p>}
      <ul>
        {customer.people.map((person) => (
          <li key={person.id} className="border-b border-hairline py-3.5 last:border-0">
            <Contact person={person} />
            {canEdit && <ChangePerson customer={customer} person={person} />}
            <Consents person={person} canEdit={canEdit} canWithdraw={canWithdraw} />
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Contact({ person }: { person: Person }) {
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h3 className="font-name">{personName(person) || people.nameless}</h3>
        {person.role && <span className="text-ink-muted">{person.role}</span>}
        {person.is_main && <StatusBadge tone="neutral">{people.main}</StatusBadge>}
      </div>
      <div className="flex flex-wrap gap-x-6">
        {person.phone && (
          <a href={`tel:${person.phone}`} className={LINK}>
            {formatPhone(person.phone)}
          </a>
        )}
        {person.email && (
          <a href={mailtoOf(person.email)} className={LINK}>
            {person.email}
          </a>
        )}
      </div>
    </>
  );
}
