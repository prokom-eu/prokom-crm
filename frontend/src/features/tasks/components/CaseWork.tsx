"use client";

import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchCaseWork } from "../api";
import { TASKS_EDIT, TASKS_VIEW } from "../permissions";
import { texts } from "../texts";
import { AddPromise, AddTask } from "./AddWork";
import { PromiseItem, TaskItem } from "./WorkItem";

/** Zadania i obietnice przy sprawie. */
export function CaseWork({ row }: { row: CaseRow }) {
  const { data: me } = useMe();
  const canSee = me?.permissions.includes(TASKS_VIEW) ?? false;
  const canEdit = me?.permissions.includes(TASKS_EDIT) ?? false;
  const work = useQuery({
    queryKey: queryKeys.caseWork(row.id),
    queryFn: () => fetchCaseWork(row.id),
    enabled: canSee,
  });
  // Bez prawa albo przy wyłączonym klocku karta sprawy działa dalej, tylko bez tej części.
  if (!canSee || isRefused(work.error)) return null;
  if (!work.data)
    return (
      <Card>
        {work.isError ? (
          <LoadProblem question={work} />
        ) : (
          <Skeleton label={texts.loading} lines={4} />
        )}
      </Card>
    );
  const { tasks, promises, has_more } = work.data;
  return (
    <>
      <Section words={texts.tasks} add={canEdit && <AddTask row={row} />}>
        {tasks.map((task) => (
          <TaskItem key={task.id} task={task} canEdit={canEdit} />
        ))}
      </Section>
      <Section words={texts.promises} add={canEdit && <AddPromise row={row} />}>
        {promises.map((promise) => (
          <PromiseItem key={promise.id} promise={promise} canEdit={canEdit} />
        ))}
      </Section>
      {has_more && <p>{texts.notAll}</p>}
    </>
  );
}

interface Props {
  words: { title: string; none: string };
  add: ReactNode;
  children: ReactNode[];
}

const Section = ({ words, add, children }: Props) => (
  <Card>
    <div className="flex flex-wrap items-center justify-between gap-x-4">
      <h2 className="text-heading font-bold">{words.title}</h2>
      {add}
    </div>
    {children.length === 0 ? (
      <p className="mt-1.5 text-ink-muted">{words.none}</p>
    ) : (
      <ul aria-label={words.title}>{children}</ul>
    )}
  </Card>
);
