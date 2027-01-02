import { formatMoney, formatQuantity } from "@/shared/format";
import { type Column, DataTable } from "@/shared/ui/DataTable";

import type { Line, Offer, Variant } from "../lib/answer";
import { rateOf } from "../lib/rate";
import { texts } from "../texts";

interface Props {
  variant: Variant;
  /** Pusta, gdy oferta ma jeden wariant bez nazwy. */
  name: string;
  basis: Offer["basis"];
  hasSummary: boolean;
}

export function OfferLines({ variant, name, basis, hasSummary }: Props) {
  const sums = [
    { name: texts.net, amount: variant.net },
    ...variant.by_rate.map((one) => ({ name: texts.vat(rateOf(one.vat_rate)), amount: one.vat })),
  ];
  return (
    <div className="flex flex-col gap-4">
      {name && <h2 className="text-heading font-bold">{name}</h2>}
      <DataTable
        caption={name || texts.lines}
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
          <div className="contents text-lead font-bold">
            <dt>{texts.toPay}</dt>
            <dd className="text-right">{formatMoney(variant.gross)}</dd>
          </div>
        </dl>
      )}
    </div>
  );
}

function columnsIn(basis: Offer["basis"]): Column<Line & { at: number }>[] {
  const { columns } = texts;
  // Opis bez ceny ma wszystko poza nazwą puste.
  return [
    { key: "name", header: columns.name, cell: (line) => <LineName line={line} /> },
    {
      key: "quantity",
      header: columns.quantity,
      cell: (line) => line.quantity && `${formatQuantity(line.quantity)} ${line.unit}`,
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
      cell: (line) => line.value && rateOf(line.vat_rate),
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
