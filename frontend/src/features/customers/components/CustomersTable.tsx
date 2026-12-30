import Link from "next/link";

import { type Column, DataTable } from "@/shared/ui/DataTable";

import type { CustomerRow } from "../api";
import { customerAddress, initialsOf, linesOf } from "../lib/customers";
import { KINDS, texts } from "../texts";

const { columns, list } = texts;

const COLUMNS: Column<CustomerRow>[] = [
  {
    key: "name",
    header: columns.name,
    cell: ({ id, name, city }) => (
      <Link href={customerAddress(id)} className="flex min-h-11.5 items-center gap-3">
        <span
          aria-hidden
          className="flex size-10 shrink-0 items-center justify-center rounded-pill bg-primary-soft text-label font-name text-primary-text"
        >
          {initialsOf(name)}
        </span>
        <span className="min-w-0">
          <span className="block font-name">{name}</span>
          {city && <span className="block text-small text-ink-muted">{city}</span>}
        </span>
      </Link>
    ),
  },
  { key: "kind", header: columns.kind, cell: ({ kind }) => KINDS[kind] },
  { key: "lines", header: columns.lines, cell: ({ lines }) => linesOf(lines) },
  { key: "owner", header: columns.owner, cell: ({ owner_name }) => owner_name },
];

export function CustomersTable({ customers }: { customers: CustomerRow[] }) {
  return (
    <DataTable caption={list.title} columns={COLUMNS} rows={customers} rowKey={({ id }) => id} />
  );
}
