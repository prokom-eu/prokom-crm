"use client";

import { PartyPopper } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import type { Day } from "../api";
import { useCaseWork } from "../hooks/useCaseWork";
import { useDay } from "../hooks/useDay";
import { useMessage } from "../hooks/useMessage";
import { useNow } from "../hooks/useNow";
import { useWhose } from "../hooks/useWhose";
import { layOut } from "../lib/day";
import { TODAY_OVERSEE } from "../permissions";
import { texts } from "../texts";
import { DoneToday, LeftAlone } from "./Aftermath";
import { DayQueue } from "./DayQueue";
import { ReactionStrip } from "./ReactionStrip";
import { WhoseDay } from "./WhoseDay";

/** Komu i w czym trzeba dziś pomóc (docs/06 §5). */
export function TodayScreen() {
  const { data: me } = useMe();
  // why: bez tego właściciel z adresem „cała firma” zobaczyłby najpierw swój dzień.
  if (!me) return <Loading />;
  return <DayOfSomebody me={me.id} canOversee={me.permissions.includes(TODAY_OVERSEE)} />;
}

function DayOfSomebody({ me, canOversee }: { me: string; canOversee: boolean }) {
  const { whose, change } = useWhose(canOversee);
  const day = useDay(whose);
  if (isRefused(day.error)) return <MissingScreen />;
  const count = layOut(day.data?.items ?? []).count;
  return (
    <main className="flex min-w-0 flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading
          title={count > 0 ? texts.title(count) : texts.clear}
          lead={count > 1 ? texts.lead : undefined}
        />
        {canOversee && <WhoseDay me={me} whose={whose} onChange={change} />}
      </div>
      {day.isPending && <Skeleton label={texts.loading} lines={6} />}
      {day.isError && !day.data && <LoadProblem question={day} />}
      {day.data && <Whole key={whose} day={day.data} isMine={whose === "MINE"} />}
    </main>
  );
}

function Whole({ day, isMine }: { day: Day; isMine: boolean }) {
  const now = useNow();
  const work = useCaseWork(day.items);
  const message = useMessage();
  const isClear = layOut(day.items).count === 0 && day.left_alone.length === 0;
  const { allDone } = texts;
  return (
    <>
      <ReactionStrip reaction={day.reaction} />
      {work.choices.isError && !work.choices.data && <LoadProblem question={work.choices} />}
      {isClear && (
        <StateMessage
          icon={PartyPopper}
          title={allDone.title}
          text={[
            isMine ? allDone.text : allDone.textOther,
            day.items.length > 0 && allDone.tomorrow,
          ]
            .filter(Boolean)
            .join(" ")}
        />
      )}
      {day.items.length > 0 && (
        <DayQueue items={day.items} work={work} now={now} withPeople={!isMine} message={message} />
      )}
      {day.has_more && <p>{texts.notAll}</p>}
      <LeftAlone cases={day.left_alone} />
      <DoneToday done={day.done} />
      {work.dialog}
    </>
  );
}

const Loading = () => (
  <main className="px-4 py-5 tablet:px-5">
    <Skeleton label={texts.loading} lines={6} />
  </main>
);
