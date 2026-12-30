import { companyDay } from "@/shared/format";

import type { Task } from "../api";

/** Na dziś jest też to, co się spóźniło. Dzień liczy się na zegarze firmy. */
export function splitByDay(tasks: Task[], now = new Date()) {
  const today = companyDay(now);
  const isForToday = ({ due_at }: Task) => companyDay(new Date(due_at)) <= today;
  return { today: tasks.filter(isForToday), later: tasks.filter((task) => !isForToday(task)) };
}
