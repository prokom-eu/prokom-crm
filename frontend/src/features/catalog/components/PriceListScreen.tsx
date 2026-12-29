"use client";

import { useQuery } from "@tanstack/react-query";
import { Tag } from "lucide-react";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ChoiceGroup } from "@/shared/ui/ChoiceGroup";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { fetchServices, type Service } from "../api";
import { EVERY_LINE, inLine, type LineChoice, lineChoices } from "../lib/priceList";
import { CATALOG_SET_RATES, CATALOG_VIEW_COST } from "../permissions";
import { texts } from "../texts";
import { Bundles } from "./Bundles";
import { AddService } from "./ServiceForms";
import { ServicesTable } from "./ServicesTable";

const { priceList, cost } = texts;

export function PriceListScreen() {
  const { data: me } = useMe();
  const may = (right: string) => me?.permissions.includes(right) ?? false;
  const services = useQuery({ queryKey: queryKeys.services, queryFn: fetchServices });
  const canChange = may(CATALOG_SET_RATES);
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={priceList.title} lead={priceList.lead} />
        {canChange && <AddService />}
      </div>
      {services.isPending && <Skeleton label={priceList.loading} lines={6} />}
      {services.isError && !services.data && (
        <div className="flex flex-col items-start gap-3">
          <ErrorNote error={services.error} />
          <Button
            tone="neutral"
            busy={services.isFetching}
            onClick={() => {
              void services.refetch();
            }}
          >
            {priceList.retry}
          </Button>
        </div>
      )}
      {services.data?.length === 0 && (
        <StateMessage
          icon={Tag}
          title={priceList.emptyTitle}
          text={canChange ? priceList.emptyForOwner : priceList.emptyForOthers}
        />
      )}
      {services.data && services.data.length > 0 && (
        <Services all={services.data} canChange={canChange} showsCost={may(CATALOG_VIEW_COST)} />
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

interface ServicesProps {
  all: Service[];
  canChange: boolean;
  showsCost: boolean;
}

function Services({ all, ...rights }: ServicesProps) {
  const [line, setLine] = useState<LineChoice>(EVERY_LINE);
  const shown = inLine(all, line);
  const examples = all.filter((service) => service.is_example).length;
  const areAllExamples = examples === all.length;
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <ChoiceGroup
          label={priceList.filter}
          options={lineChoices(priceList.everyLine)}
          value={line}
          onChange={setLine}
        />
        {examples > 0 && (
          <StatusBadge tone="warn">
            {areAllExamples ? priceList.allExamples : priceList.someExamples}
          </StatusBadge>
        )}
      </div>
      <Card>
        {shown.length > 0 ? (
          <ServicesTable
            services={shown}
            marksExamples={examples > 0 && !areAllExamples}
            {...rights}
          />
        ) : (
          <p>{priceList.noneInLine}</p>
        )}
      </Card>
    </>
  );
}
