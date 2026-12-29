"use client";

import { useInfiniteQuery } from "@tanstack/react-query";

import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate, formatTime } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchTimeline, type Happened } from "../api";
import { detailOf, titleOf } from "../lib/timeline";
import { timelineTexts } from "../timelineTexts";

export function Timeline({ customer }: { customer: string }) {
  const history = useInfiniteQuery({
    queryKey: queryKeys.customerTimeline(customer),
    queryFn: ({ pageParam }) => fetchTimeline(customer, pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: ({ events, has_more }) => (has_more ? events.at(-1)?.id : undefined),
  });
  const events = history.data?.pages.flatMap((page) => page.events);
  return (
    <Card>
      <h2 className="text-heading font-bold">{timelineTexts.title}</h2>
      {history.isPending && <Skeleton label={timelineTexts.loading} lines={4} />}
      {history.isError && <LoadProblem question={history} />}
      {events?.length === 0 && <p className="mt-2 text-ink-muted">{timelineTexts.none}</p>}
      <ol className="mt-2">
        {events?.map((event) => (
          <Entry key={event.id} event={event} />
        ))}
      </ol>
      {history.hasNextPage && (
        <Button
          tone="neutral"
          busy={history.isFetchingNextPage}
          onClick={() => {
            void history.fetchNextPage();
          }}
        >
          {timelineTexts.more}
        </Button>
      )}
    </Card>
  );
}

function Entry({ event }: { event: Happened }) {
  const detail = detailOf(event);
  return (
    <li className="flex flex-wrap justify-between gap-x-4 gap-y-1 border-b border-hairline py-3 last:border-0">
      <div className="min-w-0 flex-1 basis-56">
        <p className="font-name">{titleOf(event)}</p>
        {detail && <p className="text-small text-ink-muted">{detail}</p>}
      </div>
      <p className="text-small text-ink-muted">
        {event.actor_name || timelineTexts.automation},{" "}
        <time dateTime={event.occurred_at} className="whitespace-nowrap">
          {formatDate(event.occurred_at)} {formatTime(event.occurred_at)}
        </time>
      </p>
    </li>
  );
}
