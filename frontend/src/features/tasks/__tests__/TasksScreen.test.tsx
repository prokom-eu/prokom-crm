import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { done, refuse } from "@/features/auth/__tests__/fakeApi";
import { button } from "@/features/customers/__tests__/openCustomers";

import { splitByDay } from "../lib/tasks";
import { MINE, NOTHING, openTasks } from "./openTasks";
import { PROMISE, TASK } from "./works";

const list = async (name: string) => within(await screen.findByRole("list", { name }));

describe("podział na dni", () => {
  it("na dziś są też spóźnione, a dzień kończy się o północy w firmie", () => {
    const at = (due_at: string) => ({ ...TASK, due_at }) as Parameters<typeof splitByDay>[0][0];
    const [late, evening, tomorrow] = [
      at("2027-01-05T09:00:00Z"),
      at("2027-01-08T22:59:00Z"),
      at("2027-01-08T23:00:00Z"),
    ];

    const all = [late, evening, tomorrow];
    expect(splitByDay(all, new Date("2027-01-08T08:00:00Z"))).toEqual({
      today: [late, evening],
      later: [tomorrow],
    });
    // W UTC to jeszcze ósmy, a w firmie już dziewiąty.
    expect(splitByDay(all, new Date("2027-01-08T23:30:00Z")).later).toEqual([]);
  });
});

describe("lista zadań", () => {
  it("dzieli na dziś i później i prowadzi do sprawy", async () => {
    openTasks();

    const today = await list("Na dziś");
    expect(today.getByText("Oddać laptop")).toBeVisible();
    expect(today.getByText(/po terminie/)).toBeVisible();
    const later = await list("Później");
    expect(later.getByRole("link", { name: "Zasięg" })).toHaveAttribute("href", "/sprawy/c1");
    expect(screen.queryByRole("heading", { name: "Niedotrzymane obietnice" })).toBeNull();
  });

  it("niedotrzymana obietnica czeka na oznaczenie", async () => {
    const api = openTasks({
      [MINE]: [{ ...NOTHING, broken_promises: [PROMISE] }, NOTHING],
      "POST promises/p1/kept": done,
    });

    fireEvent.click(await button("Dotrzymane: Oddzwonię w środę"));

    await waitFor(() => {
      expect(screen.queryByText("Oddzwonię w środę")).not.toBeInTheDocument();
    });
    expect(api.bodies("POST promises/p1/kept")).toHaveLength(1);
  });

  it("mówi o kliencie, którego nie widać, bez nazwy i łącza", async () => {
    openTasks({
      [MINE]: { ...NOTHING, tasks: [{ ...TASK, case: null, has_hidden_customer: true }] },
    });

    const later = await list("Później");
    expect(later.getByText("Nie widzisz tego klienta")).toBeVisible();
    expect(later.queryByRole("link")).not.toBeInTheDocument();
  });

  it("pusta lista mówi, że to dobrze", async () => {
    openTasks({ [MINE]: NOTHING });

    expect(await screen.findByText("Nic nie czeka na zrobienie.")).toBeVisible();
    expect(screen.queryByRole("heading", { name: "Później" })).not.toBeInTheDocument();
  });

  it("bez prawa do zmian lista jest do czytania", async () => {
    openTasks({}, ["tasks.view"]);
    expect(await screen.findByText("Oddać laptop")).toBeVisible();
    expect(screen.queryAllByRole("button")).toEqual([]);
  });

  it("odmowa wygląda jak zły adres", async () => {
    openTasks({ [MINE]: refuse(403, "permission_denied") });

    expect(await screen.findByText("Nie ma tu takiego ekranu")).toBeVisible();
  });
});
