import Link from "next/link";

import { Card } from "@/shared/ui/Card";

import type { Customer } from "../api";
import { cardTexts } from "../cardTexts";
import { customerAddress, linesOf } from "../lib/customers";
import { KINDS, SOURCES, texts } from "../texts";
import { ArchiveCustomer, ChangeCustomer, ChangeOwner } from "./CustomerForms";
import { Facts } from "./Facts";

const { data } = cardTexts;
const { fields } = texts;

export function CustomerData({ customer, canEdit }: { customer: Customer; canEdit: boolean }) {
  return (
    <Card>
      <h2 className="text-heading font-bold">{data.title}</h2>
      <Facts
        facts={[
          { name: fields.kind, value: KINDS[customer.kind] },
          { name: fields.shortName, value: customer.short_name },
          { name: fields.nip, value: customer.nip },
          { name: fields.regon, value: customer.regon },
          { name: fields.lines, value: linesOf(customer.lines) },
          { name: fields.source, value: SOURCES[customer.source] },
          { name: data.referredBy, value: linkTo(customer.referred_by) },
          { name: data.payer, value: linkTo(customer.payer) },
        ]}
      />
      {canEdit && (
        <div className="mt-3 flex flex-wrap gap-x-5">
          <ChangeCustomer customer={customer} />
          <ChangeOwner customer={customer} />
          <ArchiveCustomer customer={customer} />
        </div>
      )}
    </Card>
  );
}

function linkTo(customer: Customer["payer"]) {
  return (
    customer && (
      <Link href={customerAddress(customer.id)} className="text-primary-text underline">
        {customer.name}
      </Link>
    )
  );
}
