"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, CircleCheck, Clock } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import { type DuplicatePair, fetchDuplicates } from "../api";
import { duplicateTexts as texts } from "../duplicateTexts";
import { CUSTOMERS_EDIT } from "../permissions";
import { ComparePair } from "./ComparePair";
import { PairQueue } from "./PairQueue";

/** Podwójne karty po kolei: wszystkie albo tylko te jednego klienta. */
export function DuplicatesScreen({ customer }: { customer?: string }) {
  const { data: me } = useMe();
  const found = useQuery({
    queryKey: queryKeys.duplicates(customer),
    queryFn: () => fetchDuplicates(customer),
  });
  const mayDecide = me?.permissions.includes(CUSTOMERS_EDIT);
  if (isRefused(found.error) || mayDecide === false) return <MissingScreen />;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div>
        <Button asChild tone="quiet" size="inRow">
          <Link href="/klienci">
            <ArrowLeft aria-hidden className="size-4.5" />
            {texts.back}
          </Link>
        </Button>
      </div>
      <ScreenHeading title={texts.title} lead={texts.lead} />
      {found.isPending && <Skeleton label={texts.loading} lines={6} />}
      {found.isError && !found.data && <LoadProblem question={found} />}
      {found.data && <Pairs pairs={found.data.pairs} />}
    </main>
  );
}

function Pairs({ pairs }: { pairs: DuplicatePair[] }) {
  const [postponed, setPostponed] = useState<string[]>([]);
  const waiting = pairs.filter(({ id }) => !postponed.includes(id));
  const [first, ...rest] = waiting;
  if (!first)
    return pairs.length === 0 ? (
      <StateMessage icon={CircleCheck} title={texts.doneTitle} text={texts.doneText} />
    ) : (
      <StateMessage
        icon={Clock}
        title={texts.leftTitle}
        text={texts.leftText}
        actions={
          <Button
            tone="neutral"
            onClick={() => {
              setPostponed([]);
            }}
          >
            {texts.again}
          </Button>
        }
      />
    );
  return (
    <div className="grid items-start gap-4.5 desktop:grid-cols-[2fr_1fr]">
      <ComparePair
        key={first.id}
        pair={first}
        onLater={() => {
          setPostponed((before) => [...before, first.id]);
        }}
      />
      <PairQueue
        pairs={rest}
        onPick={(id) => {
          // Wybrana para wchodzi na górę, bo te przed nią czekają na później.
          const before = waiting.slice(
            0,
            waiting.findIndex((pair) => pair.id === id),
          );
          setPostponed((skipped) => [...skipped, ...before.map((pair) => pair.id)]);
        }}
      />
    </div>
  );
}
