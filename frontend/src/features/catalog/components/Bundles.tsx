"use client";

import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/shared/api/queryKeys";
import { Card } from "@/shared/ui/Card";

import { fetchBundles } from "../api";
import { texts } from "../texts";

/** Dodatek do cennika: gdy się nie wczyta, zostaje samo wyjaśnienie. */
export function Bundles() {
  const { data: bundles = [] } = useQuery({
    queryKey: queryKeys.bundles,
    queryFn: fetchBundles,
  });
  return (
    <Card>
      <h2 className="text-heading font-bold">{texts.bundles.title}</h2>
      <p className="mt-1.5 text-ink-muted">{texts.bundles.text}</p>
      {bundles.length > 0 && (
        <ul className="mt-3 flex flex-col gap-2">
          {bundles.map(({ id, name, items }) => (
            <li key={id}>
              <span className="font-name">{name}</span>
              <span className="block text-small text-ink-muted">
                {items.map((item) => item.name).join(", ")}
              </span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
