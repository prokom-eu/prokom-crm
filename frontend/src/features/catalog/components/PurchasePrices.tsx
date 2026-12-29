import { formatDate, formatMoney } from "@/shared/format";
import { Card } from "@/shared/ui/Card";
import { type Column, DataTable } from "@/shared/ui/DataTable";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { PurchasePrice } from "../api";
import { SOURCES } from "../lib/products";
import { productTexts } from "../productTexts";
import { NewPrice } from "./ProductForms";

const { prices: texts } = productTexts;

interface Props {
  productId: string;
  prices: PurchasePrice[];
  /** Którą cenę liczymy dziś, mówi serwer. */
  currentId: string | null | undefined;
  canAdd: boolean;
}

export function PurchasePrices({ productId, prices, currentId, canAdd }: Props) {
  return (
    <Card>
      <h2 className="text-heading font-bold">{texts.title}</h2>
      <p className="mt-1.5 mb-4 text-ink-muted">{texts.lead}</p>
      {prices.length > 0 ? (
        <DataTable
          caption={texts.title}
          columns={columnsWith(currentId)}
          rows={prices}
          rowKey={({ id }) => id}
        />
      ) : (
        <p>{texts.none}</p>
      )}
      {canAdd && (
        <div className="mt-4">
          <NewPrice productId={productId} />
        </div>
      )}
    </Card>
  );
}

const columnsWith = (currentId: string | null | undefined): Column<PurchasePrice>[] => [
  {
    key: "net",
    header: texts.net,
    isNumber: true,
    cell: ({ id, net, currency }) => (
      <span className="inline-flex flex-wrap items-center gap-2">
        <span className="font-name">{formatMoney(net, currency)}</span>
        {id === currentId && <StatusBadge tone="ok">{texts.current}</StatusBadge>}
      </span>
    ),
  },
  { key: "supplier", header: texts.supplier, cell: ({ supplier }) => supplier },
  { key: "source", header: texts.source, cell: ({ source }) => SOURCES[source] },
  {
    key: "from",
    header: texts.from,
    isNumber: true,
    cell: ({ valid_from }) => formatDate(valid_from),
  },
  {
    key: "to",
    header: texts.to,
    isNumber: true,
    cell: ({ valid_to }) => (valid_to ? formatDate(valid_to) : texts.forever),
  },
];
