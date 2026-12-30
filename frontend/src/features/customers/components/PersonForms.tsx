import { FormDialog, type Mistake } from "@/features/forms/components/FormDialog";
import { ManyField } from "@/features/forms/components/ManyField";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatPhone } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addPerson, changePerson, type Customer, type Person } from "../api";
import { cardTexts } from "../cardTexts";
import { onScreen, personName } from "../lib/customers";
import { texts } from "../texts";

const { consents, people } = cardTexts;
const { fields } = texts;
const MAIN = "main";

const readPerson = (read: Read) => ({
  first_name: read("first_name"),
  last_name: read("last_name"),
  role: read("role"),
  phone: read("phone"),
  email: read("email"),
  is_main: read("is_main") === MAIN,
});

function PersonFields({ person, mistake }: { person?: Person; mistake: Mistake }) {
  const hasConsent = person?.consents.some(({ withdrawn_at }) => !withdrawn_at);
  const warning = hasConsent ? consents.endsWithChange : undefined;
  return (
    <>
      <Field
        label={fields.firstName}
        name="first_name"
        maxLength={100}
        defaultValue={person?.first_name}
      />
      <Field
        label={fields.lastName}
        name="last_name"
        maxLength={100}
        defaultValue={person?.last_name}
      />
      <Field
        label={fields.role}
        hint={fields.roleHint}
        name="role"
        maxLength={100}
        defaultValue={person?.role}
      />
      <Field
        label={fields.phone}
        hint={warning}
        name="phone"
        type="tel"
        maxLength={40}
        defaultValue={formatPhone(person?.phone ?? "")}
        error={mistake("phone")}
      />
      <Field
        label={fields.email}
        hint={warning}
        name="email"
        type="email"
        maxLength={254}
        defaultValue={person?.email}
        error={mistake("email")}
      />
      {/* Główną osobę zmienia się, wskazując inną, więc tu nie da się jej odznaczyć. */}
      {person?.is_main ? (
        <input type="hidden" name="is_main" value={MAIN} />
      ) : (
        <ManyField
          label={fields.mainHint}
          name="is_main"
          options={[{ value: MAIN, label: fields.isMain }]}
          start={[]}
        />
      )}
    </>
  );
}

export function AddPerson({ customer }: { customer: Customer }) {
  return (
    <FormDialog
      title={people.add.title}
      submit={people.add.submit}
      done={people.add.done}
      refreshes={queryKeys.customers}
      item={customer.id}
      trigger={
        <Button tone="quiet" size="inRow">
          {people.add.open}
        </Button>
      }
      save={(read, key, id) => addPerson(id, readPerson(read), key)}
    >
      {(mistake) => <PersonFields mistake={mistake} />}
    </FormDialog>
  );
}

export function ChangePerson({ customer, person }: { customer: Customer; person: Person }) {
  return (
    <FormDialog
      title={people.change.title}
      submit={people.change.submit}
      done={people.change.done}
      refreshes={queryKeys.customers}
      item={customer}
      trigger={
        <Button
          tone="quiet"
          size="inRow"
          aria-label={`${people.change.open}: ${personName(person) || people.nameless}`}
        >
          {people.change.open}
        </Button>
      }
      save={(read, _key, opened) =>
        changePerson(person.id, { ...onScreen(opened), person: readPerson(read) })
      }
    >
      {(mistake, opened) => (
        <PersonFields
          person={opened.people.find(({ id }) => id === person.id) ?? person}
          mistake={(name) => mistake(`person.${name}`)}
        />
      )}
    </FormDialog>
  );
}
