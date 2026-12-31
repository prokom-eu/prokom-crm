"use client";

import { Columns3 } from "lucide-react";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { choicesOf } from "@/features/customers/lib/customers";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { Button } from "@/shared/ui/Button";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import { useCaseSearch, useChoices } from "../hooks/useCaseSearch";
import { useFilters } from "../hooks/useFilters";
import { addressOf, type Filters, NO_FILTERS } from "../lib/cases";
import { CASES_EDIT } from "../permissions";
import { texts } from "../texts";
import { CaseFilters } from "./CaseFilters";
import { CaseViews } from "./CaseViews";
import { NewCase } from "./NewCase";
import { SavedViews } from "./SavedViews";

export function CasesScreen() {
  const { data: me } = useMe();
  const canEdit = me?.permissions.includes(CASES_EDIT) ?? false;
  const { filters, change } = useFilters();
  const [typed, setTyped] = useState("");
  const choices = useChoices();
  const { found, rows, text, isSearching } = useCaseSearch(filters, typed, me?.id);
  if (isRefused(found.error) || isRefused(choices.error)) return <MissingScreen />;

  const processes = choices.data?.processes;
  const isEmpty = processes && !isSearching && rows?.length === 0;
  const hasFilter = addressOf({ ...filters, view: "board" }) !== addressOf(NO_FILTERS);
  const failed = [found, choices].find((question) => question.isError && !question.data);
  return (
    <main className="flex min-w-0 flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={texts.title} lead={texts.lead} />
        <div className="flex flex-wrap items-center gap-2.5">
          <ChoiceGroup
            label={texts.filters.view}
            options={choicesOf<Filters["view"]>(texts.views)}
            value={filters.view}
            onChange={(view) => {
              change({ view });
            }}
          />
          {canEdit && processes && processes.length > 0 && <NewCase processes={processes} />}
        </div>
      </div>
      <CaseFilters
        filters={filters}
        onChange={change}
        processes={processes ?? []}
        typed={typed}
        onType={setTyped}
      />
      <SavedViews filters={filters} onChange={change} />
      <p role="status" className="sr-only">
        {!isSearching && rows && texts.shown(rows.length)}
      </p>
      {failed && <LoadProblem question={failed} />}
      {!failed && (!processes || (isSearching && !rows?.length)) && (
        <Skeleton label={texts.loading} lines={6} />
      )}
      {isEmpty && text && <p>{texts.nothingFound(text)}</p>}
      {isEmpty && !text && hasFilter && <p>{texts.emptyFilter}</p>}
      {isEmpty && !text && !hasFilter && (
        <StateMessage
          icon={Columns3}
          title={texts.emptyTitle}
          text={canEdit ? texts.emptyText : texts.emptyForOthers}
        />
      )}
      {found.hasNextPage && <p>{texts.notAll}</p>}
      {rows && processes && (
        <CaseViews view={filters.view} rows={rows} processes={processes} canEdit={canEdit} />
      )}
      {(found.isFetchNextPageError || found.isRefetchError) && <ErrorNote error={found.error} />}
      {found.hasNextPage && (
        <Button
          tone="neutral"
          // why: doczytanie w trakcie odświeżania przerwałoby je i zostawiło stare wersje spraw.
          busy={found.isFetching}
          onClick={() => {
            void found.fetchNextPage();
          }}
        >
          {texts.more}
        </Button>
      )}
    </main>
  );
}
