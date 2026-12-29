import Link from "next/link";

import { type Column, DataTable } from "@/shared/ui/DataTable";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { ProductRow } from "../api";
import { productAddress } from "../lib/products";
import { productTexts } from "../productTexts";

const { columns, list, wrongEan } = productTexts;

const COLUMNS: Column<ProductRow>[] = [
  {
    key: "name",
    header: columns.name,
    cell: ({ id, name, brand }) => (
      <Link href={productAddress(id)} className="flex min-h-11.5 flex-col justify-center">
        <span className="font-name">{name}</span>
        {brand && <span className="text-small text-ink-muted">{brand}</span>}
      </Link>
    ),
  },
  { key: "symbol", header: columns.symbol, cell: ({ maker_symbol }) => maker_symbol },
  {
    key: "ean",
    header: columns.ean,
    isShort: true,
    cell: ({ ean, ean_is_valid }) => (
      <span className="inline-flex flex-wrap items-center gap-2">
        {ean}
        {ean && !ean_is_valid && <StatusBadge tone="warn">{wrongEan}</StatusBadge>}
      </span>
    ),
  },
  { key: "category", header: columns.category, cell: ({ category }) => category },
  { key: "unit", header: columns.unit, isShort: true, cell: ({ unit }) => unit },
];

export function ProductsTable({ products }: { products: ProductRow[] }) {
  return (
    <DataTable caption={list.title} columns={COLUMNS} rows={products} rowKey={({ id }) => id} />
  );
}
