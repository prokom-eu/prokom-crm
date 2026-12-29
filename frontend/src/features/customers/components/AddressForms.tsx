import { ChoiceField } from "@/features/forms/components/ChoiceField";
import { FormDialog, type Mistake } from "@/features/forms/components/FormDialog";
import type { Read } from "@/features/forms/lib/read";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { addAddress, type Address, changeAddress, type Customer, removeAddress } from "../api";
import { ADDRESS_KINDS, cardTexts } from "../cardTexts";
import { addressLine, choicesOf, onScreen } from "../lib/customers";
import { texts } from "../texts";

const { addresses } = cardTexts;
const { fields } = texts;
type Kind = Address["kind"];
const KINDS = choicesOf(ADDRESS_KINDS);

const readAddress = (read: Read) => ({
  kind: read("kind") as Kind,
  street: read("street"),
  postal_code: read("postal_code"),
  city: read("city"),
});

function AddressFields({ address, mistake }: { address?: Address; mistake: Mistake }) {
  return (
    <>
      <ChoiceField
        label={fields.addressKind}
        name="kind"
        options={KINDS}
        start={address?.kind ?? "HEADQUARTERS"}
      />
      <Field label={fields.street} name="street" maxLength={200} defaultValue={address?.street} />
      <Field
        label={fields.postalCode}
        name="postal_code"
        maxLength={12}
        defaultValue={address?.postal_code}
      />
      <Field
        label={fields.city}
        name="city"
        maxLength={100}
        required
        defaultValue={address?.city}
        error={mistake("city")}
      />
    </>
  );
}

export function AddAddress({ customer }: { customer: Customer }) {
  return (
    <FormDialog
      title={addresses.add.title}
      submit={addresses.add.submit}
      done={addresses.add.done}
      refreshes={queryKeys.customers}
      item={customer.id}
      trigger={
        <Button tone="quiet" size="inRow">
          {addresses.add.open}
        </Button>
      }
      save={(read, key, id) => addAddress(id, readAddress(read), key)}
    >
      {(mistake) => <AddressFields mistake={mistake} />}
    </FormDialog>
  );
}

export function ChangeAddress({ customer, address }: { customer: Customer; address: Address }) {
  return (
    <FormDialog
      title={addresses.change.title}
      submit={addresses.change.submit}
      done={addresses.change.done}
      refreshes={queryKeys.customers}
      item={customer}
      trigger={
        <Button
          tone="quiet"
          size="inRow"
          aria-label={`${addresses.change.open}: ${addressLine(address)}`}
        >
          {addresses.change.open}
        </Button>
      }
      save={(read, _key, opened) =>
        changeAddress(address.id, { ...onScreen(opened), address: readAddress(read) })
      }
    >
      {(mistake, opened) => (
        <AddressFields
          address={opened.addresses.find(({ id }) => id === address.id) ?? address}
          mistake={(name) => mistake(`address.${name}`)}
        />
      )}
    </FormDialog>
  );
}

export function RemoveAddress({ customer, address }: { customer: Customer; address: Address }) {
  return (
    <FormDialog
      title={addresses.remove.title}
      text={addressLine(address)}
      submit={addresses.remove.submit}
      done={addresses.remove.done}
      refreshes={queryKeys.customers}
      item={customer}
      trigger={
        <Button
          tone="quiet"
          size="inRow"
          aria-label={`${addresses.remove.open}: ${addressLine(address)}`}
        >
          {addresses.remove.open}
        </Button>
      }
      save={(_read, _key, opened) => removeAddress(address.id, onScreen(opened))}
    >
      {() => null}
    </FormDialog>
  );
}
