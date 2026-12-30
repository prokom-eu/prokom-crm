import type { ReactNode } from "react";

import { type Due, dueAt } from "@/features/cases/lib/due";
import { Button } from "@/shared/ui/Button";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { finishTask, keepPromise, type Promised, type Task } from "../api";
import { useFinish } from "../hooks/useFinish";
import { texts } from "../texts";

export function TaskItem({ task, canEdit }: { task: Task; canEdit: boolean }) {
  const due: Due = task.done_at ? { tone: "ok", text: texts.tasks.finished } : dueAt(task.due_at);
  return (
    <Item title={task.title} who={task.assignee_name} due={due}>
      {canEdit && !task.done_at && (
        <Finish what={task.title} word={texts.tasks.finish} finish={() => finishTask(task.id)} />
      )}
    </Item>
  );
}

export function PromiseItem({ promise, canEdit }: { promise: Promised; canEdit: boolean }) {
  return (
    <Item title={promise.text} who={promise.promised_by_name} due={dueOfPromise(promise)}>
      {canEdit && !promise.kept_at && (
        <Finish
          what={promise.text}
          word={texts.promises.keep}
          finish={() => keepPromise(promise.id)}
        />
      )}
    </Item>
  );
}

/** Spóźniona obietnica nie liczy się jako dotrzymana, więc nie może tak wyglądać. */
function dueOfPromise({ kept_at, due_at }: Promised): Due {
  if (!kept_at) return dueAt(due_at);
  return Date.parse(kept_at) <= Date.parse(due_at)
    ? { tone: "ok", text: texts.promises.kept }
    : { tone: "neutral", text: texts.promises.keptLate };
}

interface Props {
  title: string;
  who: string;
  due: Due;
  children: ReactNode;
}

const Item = ({ title, who, due, children }: Props) => (
  <li className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-hairline py-2.5 last:border-0">
    <div className="min-w-0 flex-1 basis-40">
      <p className="font-name">{title}</p>
      <p className="text-small text-ink-muted">{who}</p>
      <StatusBadge tone={due.tone}>{due.text}</StatusBadge>
    </div>
    {children}
  </li>
);

interface FinishProps {
  what: string;
  word: string;
  finish: () => Promise<unknown>;
}

function Finish({ what, word, finish }: FinishProps) {
  const { mutate, isPending } = useFinish(finish);
  return (
    <Button
      tone="quiet"
      size="inRow"
      busy={isPending}
      aria-label={`${word}: ${what}`}
      onClick={() => {
        mutate();
      }}
    >
      {word}
    </Button>
  );
}
