import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { expect } from "vitest";

import { WITH_CAPTURE } from "@/features/capture/__tests__/openCapture";
import { ME, openShell } from "@/features/shell/__tests__/openShell";

const [first, ...others] = WITH_CAPTURE.areas;
const TASKS = { module: "tasks", label: "Zadania", path: "/zadania" };
/** Menu osoby, która ma też Zadania. */
export const WITH_TASKS = {
  areas: [{ ...first, items: [...(first?.items ?? []), TASKS] }, ...others],
};
export const SEARCH = "POST search";
export const hit = (kind: string, id: string, title: string, detail = "") => ({
  kind,
  id,
  title,
  detail,
});
export const HOTEL = hit("customer", "k1", "Hotel Zmyślony", "Anna Zmyślona, Rabka-Zdrój");
export const CAMERAS = hit("case", "c1", "Kamery w hotelu", "S/2027/00001");
export const NOTE = hit("draft", "d1", "Pan z hotelu dzwonił", "Anna Testowa");
export const hits = (...found: object[]) => ({ hits: found });

export const PARSE = "POST command/parse";
export const WATRA = { id: "k1", name: "Karczma Watra" };
const NOTHING_MORE = {
  text: "",
  customer: null,
  person: "",
  assignee: null,
  at: null,
  warning: null,
  needs: [],
  amount: null,
  number: "",
};
/** Zdanie rozpoznane przez serwer. */
export const understood = (kind: string, more: object = {}) => ({
  proposals: [{ ...NOTHING_MORE, kind, ...more }],
});

export const bar = () => screen.getByRole("combobox");
export const names = () => screen.getAllByRole("option").map((one) => one.textContent);
export const type = (value: string) => fireEvent.change(bar(), { target: { value } });
export const press = (key: string) => fireEvent.keyDown(bar(), { key });
export const focusBar = () => {
  act(() => {
    bar().focus();
  });
};

/** Pasek osoby, która ma Szybki zapis i może szukać. */
export async function openBar(answers: Parameters<typeof openShell>[0], more: string[] = []) {
  const me = { ...ME, permissions: ["search.use", "capture.use", ...more] };
  const api = openShell({ "GET menu": WITH_CAPTURE, "GET auth/me": me, ...answers });
  await screen.findByRole("combobox", { name: "Szukaj, pytaj albo zleć jednym zdaniem" });
  await waitFor(() => {
    expect(screen.getAllByRole("button", { name: /Szybko/ })[0]).toBeInTheDocument();
  });
  focusBar();
  return api;
}

/** Odpowiedź, która przychodzi dopiero na życzenie. */
export function later(answer: object) {
  const { promise, resolve } = Promise.withResolvers<Response>();
  return {
    // Przeglądarka oddaje każdemu pytaniu nową odpowiedź.
    answer: () => promise.then((one) => one.clone()),
    arrive: () =>
      act(async () => {
        resolve(Response.json(answer));
        await promise;
      }),
  };
}
