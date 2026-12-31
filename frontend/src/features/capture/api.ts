import { fetchMe } from "@/features/account/api";
import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

import type { Server } from "./lib/queue";

type Schemas = components["schemas"];
export type Draft = Schemas["Draft"];

const once = (key: string) => ({ header: { "Idempotency-Key": key } });
// why: zawieszona sieć trzymałaby całą kolejkę. Zdjęcie przy słabym zasięgu idzie długo.
const NOTE_TIME = 30_000;
const PHOTO_TIME = 5 * 60_000;

export const server: Server = {
  whoAmI: async () => (await fetchMe()).id,
  saveNote: async ({ key, note }) => {
    const { id } = await answerOf(
      api.POST("/api/v1/drafts", {
        params: once(key),
        body: note,
        signal: AbortSignal.timeout(NOTE_TIME),
      }),
    );
    return id;
  },
  savePhoto: async (draftId, { key, name, content }) => {
    const form = new FormData();
    form.append("owner_kind", "draft");
    form.append("owner_id", draftId);
    form.append("file", content, name);
    await answerOf(
      api.POST("/api/v1/files", {
        params: once(key),
        // why: typ z kontraktu opisuje plik jako tekst, a wysyłamy cały formularz.
        body: form as unknown as Schemas["NewFile"],
        signal: AbortSignal.timeout(PHOTO_TIME),
      }),
    );
  },
};

/** Do dokończenia przeze mnie: najpierw tam, gdzie klient czeka dziś. */
export const fetchDrafts = () => answerOf(api.GET("/api/v1/drafts"));
