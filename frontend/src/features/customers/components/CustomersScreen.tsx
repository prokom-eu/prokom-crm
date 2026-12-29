"use client";

import { Plus, Users } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Field } from "@/shared/ui/Field";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import { useCustomerSearch } from "../hooks/useCustomerSearch";
import { type Filter, FILTER_CHOICES, NEW_CUSTOMER } from "../lib/customers";
import { CUSTOMERS_EDIT } from "../permissions";
import { texts } from "../texts";
import { CustomersTable } from "./CustomersTable";
import { DuplicateNotice } from "./DuplicateNotice";

const { list } = texts;

export function CustomersScreen() {
  const { data: me } = useMe();
  const canEdit = me?.permissions.includes(CUSTOMERS_EDIT) ?? false;
  const [typed, setTyped] = useState("");
  const [filter, setFilter] = useState<Filter>("ALL");
  const { found, rows, text, isSearching } = useCustomerSearch(filter, typed, me?.id);
  const isEmpty = !isSearching && rows?.length === 0;
  if (isRefused(found.error)) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={list.title} lead={list.lead} />
        {canEdit && <AddLink />}
      </div>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ChoiceGroup
          label={list.filter}
          options={FILTER_CHOICES}
          value={filter}
          onChange={setFilter}
        />
        <search className="w-full max-w-120 min-w-0">
          <Field
            label={list.search}
            type="search"
            autoComplete="off"
            maxLength={100}
            value={typed}
            onChange={(event) => {
              setTyped(event.target.value);
            }}
          />
        </search>
      </div>
      <p role="status" className="sr-only">
        {!isSearching && rows && list.shown(rows.length)}
      </p>
      {canEdit && <DuplicateNotice />}
      {isSearching && !rows?.length && <Skeleton label={list.loading} lines={6} />}
      {found.isError && !rows && <LoadProblem question={found} />}
      {isEmpty && text && <p>{list.nothingFound(text)}</p>}
      {isEmpty && !text && filter !== "ALL" && <p>{list.emptyFilter}</p>}
      {isEmpty && !text && filter === "ALL" && (
        <StateMessage
          icon={Users}
          title={list.emptyTitle}
          text={canEdit ? list.emptyText : list.emptyForOthers}
        />
      )}
      {rows && rows.length > 0 && (
        <Card>
          <CustomersTable customers={rows} />
        </Card>
      )}
      {found.isFetchNextPageError && <ErrorNote error={found.error} />}
      {found.hasNextPage && (
        <Button
          tone="neutral"
          busy={found.isFetchingNextPage}
          onClick={() => {
            void found.fetchNextPage();
          }}
        >
          {list.more}
        </Button>
      )}
    </main>
  );
}

function AddLink() {
  return (
    <Button asChild>
      <Link href={NEW_CUSTOMER}>
        <Plus aria-hidden className="size-4.5" />
        {list.add}
      </Link>
    </Button>
  );
}
