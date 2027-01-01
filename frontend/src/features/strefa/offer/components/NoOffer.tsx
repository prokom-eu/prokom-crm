import { CalendarX, CloudOff, FileQuestion, Hourglass } from "lucide-react";

import { formatDay } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Logo } from "@/shared/ui/Logo";
import { StateMessage } from "@/shared/ui/StateMessage";

import type { OfferAnswer } from "../lib/answer";
import { texts } from "../texts";
import { CallButton } from "./CallButton";

type Answer = Exclude<OfferAnswer, { kind: "offer" }>;

const ICONS = {
  expired: CalendarX,
  unknown: FileQuestion,
  busy: Hourglass,
  down: CloudOff,
};

/** Link nie pokazuje oferty: co się stało i do kogo zadzwonić. `address` otwiera tę stronę od nowa. */
export function NoOffer({ answer, address }: { answer: Answer; address: string }) {
  const { title, text } = texts[answer.kind];
  return (
    <main className="mx-auto flex min-h-dvh max-w-150 flex-col gap-8 px-4 py-8">
      <Logo />
      <h1 className="sr-only">{title}</h1>
      <StateMessage
        icon={ICONS[answer.kind]}
        title={title}
        text={answer.kind === "expired" ? whyExpired(answer) : text}
        actions={
          <>
            {answer.kind === "down" && (
              <Button asChild tone="neutral">
                <a href={address}>{texts.again}</a>
              </Button>
            )}
            <CallButton phone={"phone" in answer ? answer.phone : ""} />
          </>
        }
      />
    </main>
  );
}

function whyExpired({ validUntil, hasNewer }: Extract<Answer, { kind: "expired" }>) {
  const { wasValid, text } = texts.expired;
  const until = validUntil ? `${wasValid(formatDay(validUntil))} ` : "";
  return until + (hasNewer ? texts.newer : text);
}
