import { Card } from "@/shared/ui/Card";

import type { Customer } from "../api";
import { ADDRESS_KINDS, cardTexts } from "../cardTexts";
import { addressLine } from "../lib/customers";
import { AddAddress, ChangeAddress, RemoveAddress } from "./AddressForms";

const { addresses } = cardTexts;

export function Addresses({ customer, canEdit }: { customer: Customer; canEdit: boolean }) {
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-x-4">
        <h2 className="text-heading font-bold">{addresses.title}</h2>
        {canEdit && <AddAddress customer={customer} />}
      </div>
      {customer.addresses.length === 0 && <p className="mt-1.5 text-ink-muted">{addresses.none}</p>}
      <ul>
        {customer.addresses.map((address) => (
          <li key={address.id} className="border-b border-hairline py-2.5 last:border-0">
            <p className="text-small text-ink-muted">{ADDRESS_KINDS[address.kind]}</p>
            <p>{addressLine(address)}</p>
            {canEdit && (
              <div className="flex gap-5">
                <ChangeAddress customer={customer} address={address} />
                <RemoveAddress customer={customer} address={address} />
              </div>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}
