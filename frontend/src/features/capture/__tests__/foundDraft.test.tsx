import { screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";

import { refuse } from "@/features/auth/__tests__/fakeApi";
import { goTo } from "@/features/cases/__tests__/address";

import { DRAFT, LIST, openDrafts, page } from "./openDrafts";

vi.mock("next/navigation", () => import("@/features/cases/__tests__/address"));

const ID = "01a2c9f5-d91d-76b6-8dbe-9ca29fc21311";
const ONE = `GET drafts/${ID}`;
const FOUND = { ...DRAFT, id: ID, text: "Ktoś pytał o rolki", holder_name: "Jan Próbny" };
beforeEach(() => {
  goTo(`/szybko?szkic=${ID}`);
});

it("szkic znaleziony w pasku jest na górze, także cudzy, i nie powtarza się na liście", async () => {
  openDrafts({ [ONE]: FOUND, [LIST]: page(DRAFT, FOUND) });

  const found = within(await screen.findByRole("list", { name: "Znaleziony szkic" }));
  expect(found.getByText(FOUND.text)).toBeVisible();
  expect(found.getByText("Ma dokończyć: Jan Próbny")).toBeVisible();
  expect(await screen.findByText(DRAFT.text)).toBeVisible();
  expect(screen.getAllByText(FOUND.text)).toHaveLength(1);
});

it.each([
  ["dokończony", { ...FOUND, state: "FINISHED" }],
  ["cudzy albo nieistniejący", refuse(403, "record_denied")],
])("%s: mówi, że go tu nie ma", async (_what, answer) => {
  openDrafts({ [ONE]: answer });

  expect(await screen.findByText(/^Tego szkicu już tu nie ma/)).toBeVisible();
  expect(await screen.findByText(DRAFT.text)).toBeVisible();
});

it("adres, który nie jest numerem, o nic nie pyta", async () => {
  goTo("/szybko?szkic=../me");
  const api = openDrafts();

  expect(await screen.findByText(/^Tego szkicu już tu nie ma/)).toBeVisible();
  expect(api.sent.filter(({ call }) => /^GET drafts\/(?!forgotten|reminder)/.test(call))).toEqual(
    [],
  );
});
