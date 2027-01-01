import { formatMoney, formatQuantity } from "@/shared/format";
import { type Column, DataTable } from "@/shared/ui/DataTable";

import type { Line, Offer, Variant } from "../lib/answer";
import { rateOf } from "../lib/rate";
import { texts } from "../texts";

interface Props {
  variant: Variant;
  basis: Offer["basis"];
  hasSummary: boolean;
}

export function OfferLines({ variant, basis, hasSummary }: Props) {
  const sums = [
    { name: texts.net, amount: variant.net },
    ...variant.by_rate.map((one) => ({ name: texts.vat(rateOf(one.vat_rate)), amount: one.vat })),
  ];
  return (
    <div className="flex flex-col gap-4">
      {variant.name && <h2 className="text-heading font-bold">{variant.name}</h2>}
      <DataTable
        caption={variant.name || texts.lines}
        columns={columnsIn(basis)}
        rows={variant.lines.map((line, at) => ({ ...line, at }))}
        rowKey={(line) => String(line.at)}
      />
      {hasSummary && (
        <dl className="ml-auto grid w-full max-w-90 grid-cols-[1fr_auto] gap-x-6 gap-y-1.5 tabular-nums">
          {sums.map((sum) => (
            <div key={sum.name} className="contents">
              <dt className="text-ink-muted">{sum.name}</dt>
              <dd className="text-right">{formatMoney(sum.amount)}</dd>
            </div>
          ))}
          <dt className="text-lead font-bold">{texts.toPay}</dt>
          <dd className="text-right text-lead font-bold">{formatMoney(variant.gross)}</dd>
        </dl>
      )}
    </div>
  );
}

function columnsIn(basis: Offer["basis"]): Column<Line & { at: number }>[] {
  const { columns } = texts;
  // Opis bez ceny ma te pola puste.
  const ofPriced = (line: Line, shown: string) => (line.value === null ? null : shown);
  return [
    { key: "name", header: columns.name, cell: (line) => <LineName line={line} /> },
    {
      key: "quantity",
      header: columns.quantity,
      cell: (line) => ofPriced(line, `${formatQuantity(line.quantity ?? "0")} ${line.unit}`),
      isShort: true,
    },
    {
      key: "price",
      header: columns.price[basis],
      cell: (line) => line.unit_price && <Price line={line} amount={line.unit_price} />,
      isShort: true,
    },
    {
      key: "vat",
      header: columns.vat,
      cell: (line) => ofPriced(line, rateOf(line.vat_rate)),
      isShort: true,
    },
    {
      key: "value",
      header: columns.value[basis],
      cell: (line) => line.value && <b className="font-bold">{formatMoney(line.value)}</b>,
      isShort: true,
    },
  ];
}

function LineName({ line }: { line: Line }) {
  return (
    <span className="flex flex-col gap-1">
      <b className="font-name">{line.name}</b>
      {line.description && (
        <span className="text-small whitespace-pre-wrap text-ink-muted">{line.description}</span>
      )}
      {line.parameters.map(({ name, value }) => (
        <span key={name} className="text-small text-ink-muted">
          {name}: {value}
        </span>
      ))}
    </span>
  );
}

function Price({ line, amount }: { line: Line; amount: string }) {
  return (
    <span className="flex flex-col">
      {formatMoney(amount)}
      {Number(line.discount_percent) > 0 && (
        <span className="text-small text-ink-muted">
          {texts.afterDiscount(formatQuantity(line.discount_percent))}
        </span>
      )}
    </span>
  );
}
