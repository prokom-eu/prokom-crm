import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { button, NO_WORK, openCase, press } from "@/features/cases/__tests__/openCase";
import { ME } from "@/features/shell/__tests__/openShell";

const WORK = "GET tasks/cases/c1";
const COMMENTS = "GET tasks/cases/c1/comments";
const TASK = {
  id: "t1",
  version: 1,
  title: "Zamówić anteny",
  assignee_id: "2",
  assignee_name: "Jan Próbny",
  due_at: "2099-01-08T09:00:00Z",
  done_at: null,
  origin: "PERSON",
  case: { id: "c1", number: "S/2026/00001", title: "Zasięg" },
  customer: null,
  has_hidden_customer: false,
};
const PROMISE = {
  id: "p1",
  text: "Oddzwonię w środę",
  promised_by: ME.id,
  promised_by_name: "Paulina Próbna",
  due_at: "2020-01-08T09:00:00Z",
  kept_at: null,
  contact_id: null,
  case: TASK.case,
  customer: null,
  has_hidden_customer: false,
};
const comment = (id: string, text: string) => ({
  id,
  text,
  author_id: "2",
  author_name: "Jan Próbny",
  created_at: "2026-12-29T09:00:00Z",
});
const type = (field: HTMLElement, value: string) => {
  fireEvent.change(field, { target: { value } });
};

describe("zadania i obietnice przy sprawie", () => {
  it("pokazuje, kto, do kiedy i co jest spóźnione", async () => {
    openCase({ [WORK]: { tasks: [TASK], promises: [PROMISE], has_more: false } });

    const tasks = within(await screen.findByRole("list", { name: "Zadania" }));
    expect(tasks.getByText("Zamówić anteny")).toBeVisible();
    expect(tasks.getByText("Jan Próbny")).toBeVisible();
    const promises = within(screen.getByRole("list", { name: "Obietnice" }));
    expect(promises.getByText(/po terminie/)).toBeVisible();
  });

  it("dodaje zadanie z osobą i terminem, domyślnie dla siebie", async () => {
    const api = openCase({ "POST tasks": { id: "t9" } });
    const dialog = await press("Dodaj zadanie");
    type(dialog.getByLabelText("Co zrobić"), "Zamówić anteny");
    type(dialog.getByLabelText("Do kiedy"), "2099-01-08T10:00");
    expect(await dialog.findByRole("radio", { name: "Paulina Próbna" })).toBeChecked();

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Zadanie dodane")).toBeVisible();
    expect(api.bodies("POST tasks")).toEqual([
      {
        about: { case_id: "c1" },
        task: { title: "Zamówić anteny", assignee_id: ME.id, due_at: "2099-01-08T09:00:00.000Z" },
      },
    ]);
    expect(api.keys("POST tasks")[0]).toBeTruthy();
  });

  it("dodaje obietnicę złożoną klientowi", async () => {
    const api = openCase({ "POST promises": { id: "p9" } });
    const dialog = await press("Dodaj obietnicę");
    type(dialog.getByLabelText("Co obiecaliśmy"), "Oddzwonię");
    type(dialog.getByLabelText("Do kiedy"), "2099-01-08T10:00");
    fireEvent.click(await dialog.findByRole("radio", { name: "Jan Próbny" }));

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Obietnica zapisana")).toBeVisible();
    expect(api.bodies("POST promises")).toEqual([
      {
        about: { case_id: "c1" },
        promise: { text: "Oddzwonię", promised_by: "2", due_at: "2099-01-08T09:00:00.000Z" },
      },
    ]);
  });

  it("odhacza zadanie i obietnicę, a gotowe zostają widoczne", async () => {
    const finished = { ...TASK, done_at: "2026-12-30T09:00:00Z" };
    const api = openCase({
      [WORK]: [
        { tasks: [TASK], promises: [PROMISE], has_more: false },
        { tasks: [finished], promises: [PROMISE], has_more: false },
        { tasks: [finished], promises: [], has_more: false },
      ],
      "POST tasks/t1/done": done,
      "POST promises/p1/kept": done,
    });

    fireEvent.click(await button("Zrobione: Zamówić anteny"));
    expect(await screen.findByText("zrobione")).toBeVisible();
    fireEvent.click(await button("Dotrzymane: Oddzwonię w środę"));

    await waitFor(() => {
      expect(api.bodies("POST promises/p1/kept")).toHaveLength(1);
    });
  });

  it("nieudane odhaczenie mówi, co się stało, i odświeża listę", async () => {
    const twice = refuse(409, "task_done", { title: "To zadanie jest już zrobione." });
    const api = openCase({
      [WORK]: { ...NO_WORK, tasks: [TASK] },
      "POST tasks/t1/done": twice,
    });

    fireEvent.click(await button("Zrobione: Zamówić anteny"));

    expect(await screen.findByText("To zadanie jest już zrobione.")).toBeVisible();
    await waitFor(() => {
      expect(api.bodies(WORK)).toHaveLength(2);
    });
  });

  it("bez prawa do zadań sekcji nie ma, a z samym podglądem nie ma przycisków", async () => {
    openCase({ [WORK]: { ...NO_WORK, tasks: [TASK] } }, ["cases.view", "tasks.view"]);

    expect(await screen.findByText("Zamówić anteny")).toBeVisible();
    expect(screen.queryByRole("button", { name: /Zrobione|Dodaj/ })).not.toBeInTheDocument();
  });
});

describe("komentarze", () => {
  it("są od najnowszych i doczytują starsze", async () => {
    const api = openCase({
      [COMMENTS]: [
        { comments: [comment("k2", "Nowszy")], has_more: true },
        { comments: [comment("k1", "Starszy")], has_more: false },
      ],
    });
    expect(await screen.findByText("Nowszy")).toBeVisible();

    fireEvent.click(await button("Pokaż starsze"));

    expect(await screen.findByText("Starszy")).toBeVisible();
    expect(api.bodies(COMMENTS)).toHaveLength(2);
  });

  it("dodaje komentarz i powiadamia wskazane osoby", async () => {
    const api = openCase({ "POST tasks/cases/c1/comments": { id: "k9" } });
    const dialog = await press("Dodaj komentarz");
    type(dialog.getByLabelText("Komentarz"), "Klient woli termin po feriach");
    fireEvent.click(await dialog.findByRole("checkbox", { name: "Jan Próbny" }));
    expect(dialog.queryByRole("checkbox", { name: "Paulina Próbna" })).not.toBeInTheDocument();

    fireEvent.click(dialog.getByRole("button", { name: "Dodaj" }));

    expect(await screen.findByText("Komentarz dodany")).toBeVisible();
    expect(api.bodies("POST tasks/cases/c1/comments")).toEqual([
      { text: "Klient woli termin po feriach", mentioned: ["2"] },
    ]);
  });
});
