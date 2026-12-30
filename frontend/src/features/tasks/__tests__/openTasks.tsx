import { OWNERS } from "@/features/cases/__tests__/openCase";
import { open } from "@/features/customers/__tests__/openCustomers";

import { TasksScreen } from "../components/TasksScreen";
import { TASK } from "./works";

export const MINE = "GET tasks/mine";
export const LATE = { ...TASK, id: "t2", title: "Oddać laptop", due_at: "2020-01-08T09:00:00Z" };
export const NOTHING = { tasks: [], broken_promises: [], has_more: false };
const EDITOR = ["tasks.view", "tasks.edit", "customers.view"];

export const openTasks = (answers: Parameters<typeof open>[1] = {}, permissions = EDITOR) =>
  open(
    <TasksScreen />,
    { [MINE]: { ...NOTHING, tasks: [LATE, TASK] }, "GET cases/owners": OWNERS, ...answers },
    permissions,
  );
