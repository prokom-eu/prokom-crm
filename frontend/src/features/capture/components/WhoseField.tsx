import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { CustomerField } from "@/features/cases/components/CustomerField";
import type { CardData } from "@/features/customers/api";
import { KIND_CHOICES } from "@/features/customers/lib/customers";
import { CUSTOMERS_EDIT, CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { texts as customers } from "@/features/customers/texts";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";
import { formatPhone } from "@/shared/format";
import { Field } from "@/shared/ui/Field";

import type { Draft } from "../api";
import { FIND, LATER, NEW } from "../lib/finish";
import { texts } from "../texts";

const { finish } = texts;
const { fields } = customers;
/** Więcej kart z jednym numerem to nie podpowiedź, tylko lista do przeszukania. */
const MOST = 3;

interface Props {
  draft: Draft;
  /** Gdzie w odpowiedzi serwera są uwagi do pól nowego klienta. */
  at: string;
  canAddNew?: boolean;
  mistake: Mistake;
}

/** Czyja to sprawa: rozpoznany klient, nowy, znaleziony ręcznie albo jeszcze niczyja. */
export function WhoseField({ draft, at, canAddNew = false, mistake }: Props) {
  const { data: me } = useMe();
  const [whose, setWhose] = useState("");
  const may = (permission: string) => me?.permissions.includes(permission) ?? false;
  const options = [
    ...draft.customers.slice(0, MOST).map(({ id, name }) => ({ value: id, label: name })),
    ...(canAddNew && may(CUSTOMERS_EDIT) ? [{ value: NEW, label: finish.newCustomer }] : []),
    ...(may(CUSTOMERS_VIEW) ? [{ value: FIND, label: finish.find }] : []),
    { value: LATER, label: finish.later },
  ];
  return (
    <>
      <ChoiceField
        label={finish.customer}
        name="customer"
        options={options}
        start=""
        error={mistake("customer")}
        onChange={setWhose}
      />
      {whose === NEW && <NewCustomerFields draft={draft} at={at} mistake={mistake} />}
      {whose === FIND && <CustomerField error={mistake("customer_id")} />}
    </>
  );
}

/** Nowa karta z tego, co system rozpoznał w szkicu. Reszta danych dojdzie na karcie klienta. */
export function NewCustomerFields({ draft, at, mistake }: Omit<Props, "canAddNew">) {
  const [kind, setKind] = useState<CardData["kind"]>("COMPANY");
  const [phone = ""] = draft.phones;
  const [nip = ""] = draft.nips;
  return (
    <>
      <ChoiceField
        label={fields.kind}
        name="customer_kind"
        options={KIND_CHOICES}
        start={kind}
        onChange={setKind}
      />
      <Field
        label={kind === "PERSON" ? fields.personName : fields.name}
        name="name"
        maxLength={300}
        required
        error={mistake(`${at}.name`)}
      />
      {kind !== "PERSON" && (
        <Field
          label={fields.nip}
          name="nip"
          inputMode="numeric"
          maxLength={40}
          defaultValue={nip}
          error={mistake(`${at}.nip`)}
        />
      )}
      <Field label={fields.firstName} name="first_name" maxLength={100} />
      <Field label={fields.lastName} name="last_name" maxLength={100} />
      <Field
        label={fields.phone}
        name="phone"
        type="tel"
        maxLength={40}
        defaultValue={formatPhone(phone)}
        error={mistake(`${at}.phone`)}
      />
      <Field
        label={fields.email}
        name="email"
        type="email"
        maxLength={254}
        error={mistake(`${at}.email`)}
      />
    </>
  );
}
