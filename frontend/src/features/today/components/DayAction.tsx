import Link from "next/link";
import type { ComponentProps } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { answerCase } from "@/features/cases/api";
import { cardTexts } from "@/features/cases/cardTexts";
import { TakeCase } from "@/features/cases/components/CaseActions";
import { CASES_EDIT } from "@/features/cases/permissions";
import { ActionButton } from "@/features/forms/components/ActionButton";
import { finishTask, keepPromise } from "@/features/tasks/api";
import { TASKS_EDIT } from "@/features/tasks/permissions";
import { texts as tasks } from "@/features/tasks/texts";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";

import type { DayItem } from "../api";
import type { CaseWork } from "../hooks/useCaseWork";
import { texts } from "../texts";

type Look = Pick<ComponentProps<typeof Button>, "tone" | "size" | "className">;
type Props = { item: DayItem; work: CaseWork } & Look;

/** Jeden przycisk, który zmienia się z tym, na czym stoi sprawa. */
export function DayAction({ item, work, ...look }: Props) {
  const { data: me } = useMe();
  const may = (permission: string) => me?.permissions.includes(permission) ?? false;
  const name = (word: string) => `${word}: ${item.title}`;
  if (item.kind === "DRAFT")
    return (
      // Cudzego szkicu nie ma na mojej liście.
      item.person_id === me?.id && (
        <Button asChild {...look}>
          <Link href="/szybko" aria-label={name(texts.finishDraft)}>
            {texts.finishDraft}
          </Link>
        </Button>
      )
    );
  if (item.kind !== "CASE") {
    const [word, act] =
      item.kind === "TASK" ? [tasks.tasks.finish, finishTask] : [tasks.promises.keep, keepPromise];
    return (
      may(TASKS_EDIT) && (
        <ActionButton
          {...look}
          act={() => act(item.id)}
          refreshes={queryKeys.cases}
          aria-label={name(word)}
        >
          {word}
        </ActionButton>
      )
    );
  }
  if (!may(CASES_EDIT)) return null;
  if (!item.person_id) return <TakeCase row={item} {...look} />;
  if (!item.progress?.is_answered)
    return (
      <ActionButton
        // why: po odpowiedzi w tym miejscu jest inna czynność, a nie ta sama z nowym napisem.
        key="answer"
        {...look}
        act={() => answerCase(item.id)}
        done={cardTexts.next.answered}
        refreshes={queryKeys.cases}
        aria-label={name(cardTexts.next.answer)}
      >
        {cardTexts.next.answer}
      </ActionButton>
    );
  const stage = work.nextStage(item);
  if (!stage) return null;
  return (
    <Button
      {...look}
      busy={work.isMoving(item)}
      aria-label={name(texts.forward(stage.name))}
      onClick={() => {
        work.forward(item);
      }}
    >
      {texts.forward(stage.name)}
    </Button>
  );
}
