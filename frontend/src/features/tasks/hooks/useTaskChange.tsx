import { useState } from "react";

import type { Line } from "@/shared/lines";

import type { Task } from "../api";
import { ChangeTask } from "../components/TaskForms";

/** Jedno okno poprawiania nad całą listą: zadanie może w tym czasie zmienić miejsce albo zniknąć. */
export function useTaskChange(tasks: Task[], line?: Line) {
  const [asked, ask] = useState<Task | null>(null);
  const close = () => {
    ask(null);
  };
  const dialog = asked && (
    <ChangeTask
      key={asked.id}
      task={tasks.find(({ id }) => id === asked.id) ?? asked}
      line={line}
      onClose={close}
    />
  );
  return { ask, dialog };
}
