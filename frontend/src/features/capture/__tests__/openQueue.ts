import { ApiProblem } from "@/shared/api/problem";

import { createQueue, type Server } from "../lib/queue";
import { memoryStore, type Waiting } from "../lib/waiting";

export const ANNA = "anna";
export const photo = (key: string) => ({ key, name: `${key}.jpg`, content: new Blob([key]) });
export const noteAt = (minute: number, more: Partial<Waiting> = {}): Waiting => ({
  key: `n${String(minute)}`,
  personId: ANNA,
  note: {
    text: `Zapis ${String(minute)}`,
    phone: "",
    waits_today: false,
    captured_at: `2026-12-31T08:0${String(minute)}:00.000Z`,
  },
  photos: [],
  ...more,
});

export function setUp(server: Partial<Server> = {}, store = memoryStore()) {
  const calls: string[] = [];
  const queue = createQueue({
    store,
    server: {
      whoAmI: () => Promise.resolve(ANNA),
      saveNote: ({ key }) => {
        calls.push(key);
        return Promise.resolve(`draft-${key}`);
      },
      savePhoto: (draftId, { key }) => {
        calls.push(`${draftId}/${key}`);
        return Promise.resolve();
      },
      ...server,
    },
    explain: ({ message }) => message,
    onSent: () => {
      calls.push("sent");
    },
  });
  return { queue, store, calls };
}

export const noNetwork = () => Promise.reject(new TypeError("Failed to fetch"));
export const refused = (status: number, code = "refused") =>
  new ApiProblem(status, { title: "Nie da się", code });
