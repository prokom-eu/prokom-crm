"use client";

import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query";
import { Package } from "lucide-react";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";
import { useSettled } from "@/shared/useSettled";

import { fetchProducts } from "../api";
import { CATALOG_EDIT } from "../permissions";
import { productTexts } from "../productTexts";
import { AddProduct } from "./ProductForms";
import { ProductsTable } from "./ProductsTable";

const { list } = productTexts;

export function ProductsScreen() {
  const { data: me } = useMe();
  const canEdit = me?.permissions.includes(CATALOG_EDIT) ?? false;
  const [typed, setTyped] = useState("");
  const text = useSettled(typed.trim());
  const products = useInfiniteQuery({
    queryKey: queryKeys.products(text),
    queryFn: ({ pageParam }) => fetchProducts(text, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: ({ rows, has_more }) => (has_more ? rows.at(-1)?.id : undefined),
    // Poprzedni wynik zostaje, dopóki nie przyjdzie nowy, więc lista nie miga przy pisaniu.
    placeholderData: keepPreviousData,
  });
  const rows = products.data?.pages.flatMap((page) => page.rows);
  // why: dopóki wisi poprzedni wynik, nie wiadomo, czy nowego naprawdę nie ma.
  const isSearching = products.isPending || products.isPlaceholderData;
  const isEmpty = !isSearching && rows?.length === 0;
  if (isRefused(products.error)) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={list.title} lead={list.lead} />
        {canEdit && <AddProduct />}
      </div>
      <search className="max-w-120">
        <Field
          label={list.search}
          type="search"
          maxLength={100}
          value={typed}
          onChange={(event) => {
            setTyped(event.target.value);
          }}
        />
      </search>
      <p role="status" className="sr-only">
        {!isSearching && rows && list.shown(rows.length)}
      </p>
      {isSearching && !rows?.length && <Skeleton label={list.loading} lines={6} />}
      {products.isError && !rows && <LoadProblem question={products} />}
      {isEmpty && text && <p>{list.nothingFound(text)}</p>}
      {me && isEmpty && !text && (
        <StateMessage
          icon={Package}
          title={list.emptyTitle}
          text={canEdit ? list.emptyForEditor : list.emptyForOthers}
        />
      )}
      {rows && rows.length > 0 && (
        <Card>
          <ProductsTable products={rows} />
        </Card>
      )}
      {products.isFetchNextPageError && <ErrorNote error={products.error} />}
      {products.hasNextPage && (
        <Button
          tone="neutral"
          busy={products.isFetchingNextPage}
          onClick={() => {
            void products.fetchNextPage();
          }}
        >
          {list.more}
        </Button>
      )}
    </main>
  );
}
