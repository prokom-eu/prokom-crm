import { Card } from "@/shared/ui/Card";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { Product } from "../api";
import { vatLabel } from "../lib/products";
import { productTexts } from "../productTexts";

const { card, columns } = productTexts;

export function ProductDetails({ product }: { product: Product }) {
  const facts = [
    { name: columns.symbol, value: product.maker_symbol },
    { name: columns.ean, value: product.ean },
    { name: columns.category, value: product.category },
    { name: columns.unit, value: product.unit },
    { name: card.vat, value: vatLabel(product.vat_rate) },
  ].filter(({ value }) => value);
  return (
    <Card>
      <h2 className="text-heading font-bold">{card.details}</h2>
      <Facts facts={facts} />
      {product.ean && !product.ean_is_valid && (
        <div className="mt-3">
          <StatusBadge tone="warn">{card.wrongEan}</StatusBadge>
        </div>
      )}
      {product.parameters.length > 0 && (
        <>
          <h3 className="mt-5 font-name">{card.parameters}</h3>
          <Facts facts={product.parameters} />
        </>
      )}
    </Card>
  );
}

function Facts({ facts }: { facts: { name: string; value: string }[] }) {
  return (
    <dl className="mt-2">
      {facts.map(({ name, value }, position) => (
        <div
          // why: w pliku katalogu ten sam parametr może wystąpić dwa razy.
          key={`${name}-${String(position)}`}
          className="flex gap-3 border-b border-hairline py-2.5 last:border-0"
        >
          <dt className="w-32 shrink-0 text-small text-ink-muted">{name}</dt>
          <dd className="min-w-0 flex-1 tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
