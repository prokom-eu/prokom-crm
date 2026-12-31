import { Clock, Phone } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { CASES_EDIT } from "@/features/cases/permissions";
import { formatPhone } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { HeroCard } from "@/shared/ui/HeroCard";

import type { DayItem } from "../api";
import type { CaseWork } from "../hooks/useCaseWork";
import type { Message } from "../hooks/useMessage";
import { customerOf, leftOf, messageFor, reasonOf, whoOf } from "../lib/day";
import { texts } from "../texts";
import { DayAction } from "./DayAction";
import { ReadyMessage } from "./ReadyMessage";

/** Na telefonie jeden duży przycisk na całą szerokość, a pozostałe mniejsze pod nim. */
const WIDE = "max-tablet:w-full";
const NEXT = "tablet:min-h-14 max-tablet:flex-auto";

interface Props {
  item: DayItem;
  work: CaseWork;
  now: Date;
  withPeople: boolean;
  message: Message;
}

/** Najpilniejsza rzecz: dlaczego teraz, ile zostało czasu i co z nią zrobić. */
export function FirstThing({ item, work, now, withPeople, message }: Props) {
  const { data: me } = useMe();
  const start = messageFor(item, me?.full_name ?? "", now);
  const canStep = item.person_id && item.progress?.is_answered;
  const about = [
    customerOf(item),
    item.step && texts.step(item.step),
    whoOf(item, withPeople),
  ].filter(Boolean);
  return (
    <div className={start ? "grid gap-4.5 desktop:grid-cols-[3fr_2fr]" : ""}>
      <HeroCard
        eyebrow={reasonOf(item)}
        title={item.title}
        text={about.join(". ")}
        aside={
          <p className="inline-flex items-center gap-2 rounded-pill bg-on-color-sunken px-4 py-2 text-lead font-name">
            <Clock aria-hidden className="size-5 shrink-0" />
            {leftOf(item, now)}
          </p>
        }
        actions={
          <>
            <DayAction item={item} work={work} tone="onColor" size="large" className={WIDE} />
            {item.phone && (
              <Button asChild tone="onColorQuiet" className={NEXT}>
                <a href={`tel:${item.phone}`}>
                  <Phone aria-hidden className="size-5 shrink-0" />
                  {texts.call(formatPhone(item.phone))}
                </a>
              </Button>
            )}
            {canStep && me?.permissions.includes(CASES_EDIT) && (
              <Button
                tone="onColorQuiet"
                className={NEXT}
                onClick={() => {
                  work.changeStep(item);
                }}
              >
                {texts.changeStep}
              </Button>
            )}
            {item.case && (
              <Button asChild tone="onColorQuiet" className={NEXT}>
                <Link href={`/sprawy/${item.case.id}`}>{texts.openCase}</Link>
              </Button>
            )}
          </>
        }
      />
      {start && (
        <ReadyMessage
          text={message.written(item.id) ?? start}
          onWrite={(text) => {
            message.write(item.id, text);
          }}
        />
      )}
    </div>
  );
}
