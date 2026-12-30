"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchProduct } from "../api";
import { CATALOG_EDIT } from "../permissions";
import { productTexts } from "../productTexts";
import { ProductDetails } from "./ProductDetails";
import { ChangeProduct } from "./ProductForms";
import { PurchasePrices } from "./PurchasePrices";

const { card } = productTexts;

export function ProductScreen({ id }: { id: string }) {
  const { data: me } = useMe();
  const canEdit = me?.permissions.includes(CATALOG_EDIT) ?? false;
  const question = useQuery({ queryKey: queryKeys.product(id), queryFn: () => fetchProduct(id) });
  const product = question.data;
  if (isRefused(question.error)) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div>
        <Button asChild tone="quiet" size="inRow">
          <Link href="/katalog">
            <ArrowLeft aria-hidden className="size-4.5" />
            {card.back}
          </Link>
        </Button>
      </div>
      {question.isPending && <Skeleton label={card.loading} lines={6} />}
      {question.isError && !product && <LoadProblem question={question} />}
      {product && (
        <>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <ScreenHeading title={product.name} lead={product.brand || undefined} />
            {canEdit && <ChangeProduct product={product} />}
          </div>
          <div className="grid items-start gap-4 desktop:grid-cols-2">
            <ProductDetails product={product} />
            {/* Serwer nie przysyła cen osobie, która nie może ich widzieć. */}
            {product.prices && (
              <PurchasePrices
                productId={id}
                prices={product.prices}
                currentId={product.current_price_id}
                canAdd={canEdit}
              />
            )}
          </div>
        </>
      )}
    </main>
  );
}
