import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { Card } from "@/shared/ui/Card";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { DayItem } from "../api";
import type { CaseWork } from "../hooks/useCaseWork";
import { addressOf, customerOf, dueOf, layOut, reasonOf } from "../lib/day";
import { texts } from "../texts";
import { DayAction } from "./DayAction";
import { FirstThing } from "./FirstThing";

const COLUMNS = [
  "",
  "",
  "tablet:grid-cols-2",
  "tablet:grid-cols-2 desktop:grid-cols-3",
  "tablet:grid-cols-2 desktop:grid-cols-4",
];

interface Props {
  items: DayItem[];
  work: CaseWork;
  now: Date;
  /** Przy cudzym dniu i całej firmie widać, kto się tym zajmuje. */
  withPeople: boolean;
}

/** Jedna lista w kolejności pilności: karta główna, kafle i wiersze to tylko jej wygląd. */
export function DayQueue({ items, work, now, withPeople }: Props) {
  const { first, tiles, rest } = layOut(items);
  const shared = { work, now, withPeople };
  return (
    <ol
      aria-label={texts.queue}
      className={`grid items-stretch gap-4.5 ${COLUMNS[tiles.length] ?? ""}`}
    >
      {first && (
        <li className="col-span-full" key={first.id}>
          <FirstThing item={first} work={work} now={now} />
        </li>
      )}
      {tiles.map((item) => (
        <li key={item.id} className="min-w-0">
          <Card className="flex h-full flex-col justify-between gap-3">
            <About item={item} {...shared} />
            <DayAction item={item} work={work} tone="neutral" />
          </Card>
        </li>
      ))}
      {rest.map((item) => (
        <li key={item.id} className="col-span-full">
          <Card className="flex flex-wrap items-center justify-between gap-x-5 gap-y-1 py-3">
            <About item={item} {...shared} />
            {item.situation !== "TOMORROW" && (
              <DayAction item={item} work={work} tone="quiet" size="inRow" />
            )}
          </Card>
        </li>
      ))}
    </ol>
  );
}

function About({ item, now, withPeople }: Omit<Props, "items"> & { item: DayItem }) {
  const { data: me } = useMe();
  const address = addressOf(item, me?.id);
  const due = dueOf(item, now);
  const isLater = item.situation === "TOMORROW";
  const isFree = item.kind === "CASE" && !item.person_id;
  const who = isFree ? texts.nobody : withPeople && item.person_name;
  return (
    <div className="flex min-w-0 flex-1 basis-60 flex-col items-start gap-1">
      <p className="text-small text-ink-muted">{reasonOf(item)}</p>
      <p className={`line-clamp-3 text-lead font-name ${isLater ? "text-ink-muted" : ""}`}>
        {address ? (
          <Link href={address} className="inline-flex min-h-11 items-center underline">
            {item.title}
          </Link>
        ) : (
          item.title
        )}
      </p>
      <p className="text-small text-ink-muted">
        {[customerOf(item), item.step, who].filter(Boolean).join(" · ")}
      </p>
      <StatusBadge tone={due.tone}>{due.text}</StatusBadge>
    </div>
  );
}
