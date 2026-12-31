import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

import type { Asking, Server } from "./lib/queue";

type Schemas = components["schemas"];
export type Draft = Schemas["Draft"];

const once = (key: string) => ({ header: { "Idempotency-Key": key } });
/** Limit czasu i to, czy zapytanie jest pracą człowieka. */
const within = (time: number, { isInBackground }: Asking) => ({
  signal: AbortSignal.timeout(time),
  ...(isInBackground && { headers: { "X-Session-Prolong": "no" } }),
});
// why: zawieszona sieć trzymałaby całą kolejkę. Zdjęcie przy słabym zasięgu idzie długo.
const NOTE_TIME = 30_000;
const PHOTO_TIME = 5 * 60_000;

export const server: Server = {
  whoAmI: async (asking) =>
    (await answerOf(api.GET("/api/v1/auth/me", within(NOTE_TIME, asking)))).id,
  saveNote: async ({ key, note, personId }, asking) => {
    const { id } = await answerOf(
      api.POST("/api/v1/drafts", {
        params: once(key),
        // Serwer odmówi, jeśli w tej chwili jest zalogowany kto inny.
        body: { ...note, author_id: personId },
        ...within(NOTE_TIME, asking),
      }),
    );
    return id;
  },
  savePhoto: async (draftId, { key, name, content }, asking) => {
    const form = new FormData();
    form.append("owner_kind", "draft");
    form.append("owner_id", draftId);
    form.append("file", content, name);
    await answerOf(
      api.POST("/api/v1/files", {
        params: once(key),
        // why: typ z kontraktu opisuje plik jako tekst, a wysyłamy cały formularz.
        body: form as unknown as Schemas["NewFile"],
        ...within(PHOTO_TIME, asking),
      }),
    );
  },
};

/** Do dokończenia przeze mnie: najpierw tam, gdzie klient czeka dziś. */
export const fetchDrafts = (asking: Asking = { isInBackground: false }) =>
  answerOf(api.GET("/api/v1/drafts", within(NOTE_TIME, asking)));

export const fetchDraft = (id: string) =>
  answerOf(api.GET("/api/v1/drafts/{id}", { params: { path: { id } } }));

/** Tylko dla właścicieli systemu: czego nikt nie dokończył od trzech dni. */
export const fetchForgotten = () => answerOf(api.GET("/api/v1/drafts/forgotten"));

const at = (id: string) => ({ path: { id } });

export const finishDraft = (id: string, body: Schemas["FinishedDraft"], key: string) =>
  answerOf(api.POST("/api/v1/drafts/{id}/finish", { params: { ...at(id), ...once(key) }, body }));

export const changeDraft = (id: string, body: Schemas["ChangedDraft"]) =>
  answerOf(api.PUT("/api/v1/drafts/{id}", { params: at(id), body }));

export const rejectDraft = (id: string, body: Schemas["Rejection"]) =>
  answerOf(api.POST("/api/v1/drafts/{id}/reject", { params: at(id), body }));

export const handOver = (id: string, holder_id: string) =>
  answerOf(api.PUT("/api/v1/drafts/{id}/holder", { params: at(id), body: { holder_id } }));

export const fetchHolders = async () => (await answerOf(api.GET("/api/v1/drafts/holders"))).holders;

export const fetchReminderHour = () => answerOf(api.GET("/api/v1/drafts/reminder-hour"));

export const changeReminderHour = (hour: string) =>
  answerOf(api.PUT("/api/v1/drafts/reminder-hour", { body: { at: hour } }));
