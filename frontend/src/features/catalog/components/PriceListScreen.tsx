"use client";

import { useQuery } from "@tanstack/react-query";
import { Tag } from "lucide-react";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import { fetchServices } from "../api";
import { EVERY_LINE, type LineChoice } from "../lib/priceList";
import { CATALOG_SET_RATES, CATALOG_VIEW_COST } from "../permissions";
import { texts } from "../texts";
import { Bundles } from "./Bundles";
import { AddService } from "./ServiceForms";
import { Services } from "./Services";

const { priceList, cost } = texts;

export function PriceListScreen() {
  const { data: me } = useMe();
  const may = (right: string) => me?.permissions.includes(right) ?? false;
  const services = useQuery({ queryKey: queryKeys.services, queryFn: fetchServices });
  const [line, setLine] = useState<LineChoice>(EVERY_LINE);
  const showLine = (saved: LineChoice) => {
    if (saved !== EVERY_LINE && saved !== line) setLine(EVERY_LINE);
  };
  const canChange = may(CATALOG_SET_RATES);
  if (isRefused(services.error)) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={priceList.title} lead={priceList.lead} />
        {canChange && <AddService onLine={showLine} />}
      </div>
      {services.isPending && <Skeleton label={priceList.loading} lines={6} />}
      {services.isError && !services.data && <LoadProblem question={services} />}
      {me && services.data?.length === 0 && (
        <StateMessage
          icon={Tag}
          title={priceList.emptyTitle}
          text={canChange ? priceList.emptyForOwner : priceList.emptyForOthers}
        />
      )}
      {services.data && services.data.length > 0 && (
        <Services
          all={services.data}
          line={line}
          onFilter={setLine}
          showsCost={may(CATALOG_VIEW_COST)}
          onLine={canChange ? showLine : undefined}
        />
      )}
      <div className="grid gap-4 desktop:grid-cols-2">
        <Bundles />
        {may(CATALOG_VIEW_COST) && (
          <Card>
            <h2 className="text-heading font-bold">{cost.title}</h2>
            <p className="mt-1.5 text-ink-muted">{cost.text}</p>
          </Card>
        )}
      </div>
    </main>
  );
}
