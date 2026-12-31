import { useMe } from "@/features/account/hooks/useMe";
import { CustomerField } from "@/features/cases/components/CustomerField";
import { CUSTOMERS_EDIT, CUSTOMERS_VIEW } from "@/features/customers/permissions";
import { ChoiceField } from "@/features/forms/components/ChoiceField";
import type { Mistake } from "@/features/forms/components/FormDialog";

import type { Draft } from "../api";
import type { Written } from "../hooks/useWritten";
import { FIND, LATER, NEW } from "../lib/finish";
import { texts } from "../texts";
import { NewCustomerFields } from "./NewCustomerFields";

const { finish } = texts;
/** Więcej kart z jednym numerem to nie podpowiedź, tylko lista do przeszukania. */
const MOST = 3;

interface Props {
  draft: Draft;
  /** Gdzie w odpowiedzi serwera są uwagi do pól nowego klienta. */
  at: string;
  canAddNew?: boolean;
  written: Written;
  mistake: Mistake;
}

/** Czyja to sprawa: rozpoznany klient, nowy, znaleziony ręcznie albo jeszcze niczyja. */
export function WhoseField({ draft, at, canAddNew = false, written, mistake }: Props) {
  const { data: me } = useMe();
  const may = (permission: string) => me?.permissions.includes(permission) ?? false;
  const options = [
    ...draft.customers.slice(0, MOST).map(({ id, name }) => ({ value: id, label: name })),
    ...(canAddNew && may(CUSTOMERS_EDIT) ? [{ value: NEW, label: finish.newCustomer }] : []),
    ...(may(CUSTOMERS_VIEW) ? [{ value: FIND, label: finish.find }] : []),
    { value: LATER, label: finish.later },
  ];
  // Zadanie nie zakłada klienta, więc „Nowy klient” wybrany przy sprawie tu nie obowiązuje.
  const kept = written.of("customer");
  const whose = options.some(({ value }) => value === kept) ? kept : "";
  return (
    <>
      <ChoiceField
        label={finish.customer}
        name="customer"
        options={options}
        start={whose}
        error={mistake("customer")}
        onChange={(value) => {
          written.keep("customer", value);
        }}
      />
      {whose === NEW && (
        <NewCustomerFields draft={draft} at={at} written={written} mistake={mistake} />
      )}
      {whose === FIND && <CustomerField error={mistake("customer_id")} />}
    </>
  );
}
