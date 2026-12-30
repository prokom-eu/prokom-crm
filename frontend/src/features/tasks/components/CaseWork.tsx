"use client";

import { useQuery } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import type { CaseRow } from "@/features/cases/api";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { queryKeys } from "@/shared/api/queryKeys";
import { Card } from "@/shared/ui/Card";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchCaseWork } from "../api";
import { useTaskChange } from "../hooks/useTaskChange";
import { TASKS_EDIT, TASKS_VIEW } from "../permissions";
import { texts } from "../texts";
import { AddPromise } from "./AddPromise";
import { AddTask } from "./TaskForms";
import { PromiseItem, TaskItem } from "./WorkItem";
import { WorkSection } from "./WorkSection";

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
  const { ask, dialog } = useTaskChange(work.data?.tasks ?? [], row.line);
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
      <WorkSection
        title={texts.tasks.title}
        none={texts.tasks.none}
        add={canEdit && <AddTask row={row} />}
      >
        {tasks.map((task) => (
          <TaskItem key={task.id} task={task} canEdit={canEdit} onChange={ask} />
        ))}
      </WorkSection>
      <WorkSection
        title={texts.promises.title}
        none={texts.promises.none}
        add={canEdit && <AddPromise row={row} />}
      >
        {promises.map((promise) => (
          <PromiseItem key={promise.id} promise={promise} canEdit={canEdit} />
        ))}
      </WorkSection>
      {has_more && <p>{texts.notAll}</p>}
      {dialog}
    </>
  );
}
