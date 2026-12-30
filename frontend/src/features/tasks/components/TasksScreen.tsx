"use client";

import { useQuery } from "@tanstack/react-query";

import { useMe } from "@/features/account/hooks/useMe";
import { LoadProblem } from "@/features/forms/components/LoadProblem";
import { isRefused } from "@/features/forms/lib/advice";
import { MissingScreen } from "@/features/shell/components/MissingScreen";
import { ScreenHeading } from "@/features/shell/components/ScreenHeading";
import { queryKeys } from "@/shared/api/queryKeys";
import { Skeleton } from "@/shared/ui/Skeleton";

import { fetchMyWork, type Task } from "../api";
import { useTaskChange } from "../hooks/useTaskChange";
import { splitByDay } from "../lib/tasks";
import { TASKS_EDIT } from "../permissions";
import { texts } from "../texts";
import { NewTask } from "./TaskForms";
import { AboutWork, PromiseItem, TaskItem } from "./WorkItem";
import { WorkSection } from "./WorkSection";

const { screen } = texts;

/** Moja lista: co na dziś, co później i czego nie dotrzymałem. */
export function TasksScreen() {
  const { data: me } = useMe();
  const canEdit = me?.permissions.includes(TASKS_EDIT) ?? false;
  const work = useQuery({ queryKey: queryKeys.myWork, queryFn: fetchMyWork });
  const tasks = work.data?.tasks ?? [];
  const { ask, dialog } = useTaskChange(tasks);
  if (isRefused(work.error)) return <MissingScreen />;
  const { today, later } = splitByDay(tasks);
  const broken = work.data?.broken_promises ?? [];
  const item = (task: Task) => (
    <TaskItem
      key={task.id}
      task={task}
      canEdit={canEdit}
      onChange={ask}
      note={<AboutWork work={task} />}
    />
  );
  return (
    <main className="flex min-w-0 flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <ScreenHeading title={screen.title} lead={screen.lead} />
        {canEdit && <NewTask />}
      </div>
      {work.isPending && <Skeleton label={texts.loading} lines={6} />}
      {work.isError && !work.data && <LoadProblem question={work} />}
      {work.data && (
        <div className="grid items-start gap-4.5 desktop:grid-cols-2">
          <WorkSection title={screen.today} none={texts.tasks.none}>
            {today.map(item)}
          </WorkSection>
          <div className="flex min-w-0 flex-col gap-4.5">
            {broken.length > 0 && (
              <WorkSection title={screen.broken}>
                {broken.map((promise) => (
                  <PromiseItem
                    key={promise.id}
                    promise={promise}
                    canEdit={canEdit}
                    note={<AboutWork work={promise} />}
                  />
                ))}
              </WorkSection>
            )}
            {later.length > 0 && <WorkSection title={screen.later}>{later.map(item)}</WorkSection>}
          </div>
        </div>
      )}
      {work.data?.has_more && <p>{texts.notAll}</p>}
      {dialog}
    </main>
  );
}
