import Link from "next/link";
import type { ReactNode } from "react";

import { caseAddress } from "@/features/cases/lib/cases";
import { type Due, dueAt } from "@/features/cases/lib/due";
import { customerAddress } from "@/features/customers/lib/customers";
import { ActionButton } from "@/features/forms/components/ActionButton";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { finishTask, keepPromise, type Promised, type Task } from "../api";
import { texts } from "../texts";

const LINK = "inline-flex min-h-11 items-center text-primary-text underline";

interface TaskProps {
  task: Task;
  canEdit: boolean;
  onChange: (task: Task) => void;
  /** Co napisać pod spodem. Przy sprawie: kto to zrobi, a na mojej liście: czego dotyczy. */
  note?: ReactNode;
}

export function TaskItem({ task, canEdit, onChange, note = task.assignee_name }: TaskProps) {
  const due: Due = task.done_at ? { tone: "ok", text: texts.tasks.finished } : dueAt(task.due_at);
  return (
    <Item title={task.title} note={note} due={due}>
      {canEdit && !task.done_at && (
        <div className="flex gap-5">
          <Button
            tone="quiet"
            size="inRow"
            // why: po zapisie zadanie bywa w innej części listy, a fokus wraca po tym `id`.
            id={`change-${task.id}`}
            aria-label={`${texts.tasks.change.open}: ${task.title}`}
            onClick={() => {
              onChange(task);
            }}
          >
            {texts.tasks.change.open}
          </Button>
          <Finish what={task.title} word={texts.tasks.finish} finish={() => finishTask(task.id)} />
        </div>
      )}
    </Item>
  );
}

interface PromiseProps {
  promise: Promised;
  canEdit: boolean;
  note?: ReactNode;
}

export function PromiseItem({ promise, canEdit, note = promise.promised_by_name }: PromiseProps) {
  return (
    <Item title={promise.text} note={note} due={dueOfPromise(promise)}>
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

/** Sprawa i klient, których to dotyczy. Zadanie bez nich nie ma tu nic. */
export const AboutWork = ({ work }: { work: Task | Promised }) => (
  <span className="flex flex-wrap gap-x-4">
    {work.case && (
      <Link href={caseAddress(work.case.id)} className={LINK}>
        {work.case.title}
      </Link>
    )}
    {work.customer && (
      <Link href={customerAddress(work.customer.id)} className={LINK}>
        {work.customer.name}
      </Link>
    )}
    {work.has_hidden_customer && texts.screen.hidden}
  </span>
);

/** Spóźniona obietnica nie liczy się jako dotrzymana, więc nie może tak wyglądać. */
function dueOfPromise({ kept_at, due_at }: Promised): Due {
  if (!kept_at) return dueAt(due_at);
  return Date.parse(kept_at) <= Date.parse(due_at)
    ? { tone: "ok", text: texts.promises.kept }
    : { tone: "neutral", text: texts.promises.keptLate };
}

interface Props {
  title: string;
  note: ReactNode;
  due: Due;
  children: ReactNode;
}

const Item = ({ title, note, due, children }: Props) => (
  <li className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-hairline py-2.5 last:border-0">
    <div className="min-w-0 flex-1 basis-40">
      <p className="font-name">{title}</p>
      <div className="text-small text-ink-muted">{note}</div>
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

const Finish = ({ what, word, finish }: FinishProps) => (
  <ActionButton
    tone="quiet"
    size="inRow"
    act={finish}
    refreshes={queryKeys.cases}
    aria-label={`${word}: ${what}`}
  >
    {word}
  </ActionButton>
);
