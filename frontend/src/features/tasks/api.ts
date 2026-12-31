import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type Comment = Schemas["Comment"];
export type Promised = Schemas["Promise"];
export type Task = Schemas["Task"];
export type NewTask = Schemas["NewTask"];

const at = (id: string) => ({ path: { id } });
const once = (key: string) => ({ header: { "Idempotency-Key": key } });

/** Co mam do zrobienia i czego nie dotrzymałem. */
export const fetchMyWork = () => answerOf(api.GET("/api/v1/tasks/mine"));

export const fetchCaseWork = (id: string) =>
  answerOf(api.GET("/api/v1/tasks/cases/{id}", { params: at(id) }));

export const addTask = (body: NewTask, key: string) =>
  answerOf(api.POST("/api/v1/tasks", { params: once(key), body }));

export const changeTask = (id: string, body: Schemas["ChangedTask"]) =>
  answerOf(api.PUT("/api/v1/tasks/{id}", { params: at(id), body }));

/** „Cofnij” zaraz po dodaniu. Później serwer odmówi. */
export const withdrawTask = (id: string) =>
  answerOf(api.DELETE("/api/v1/tasks/{id}", { params: at(id) }));

export const finishTask = (id: string) =>
  answerOf(api.POST("/api/v1/tasks/{id}/done", { params: at(id) }));

export const givePromise = (body: Schemas["NewPromise"], key: string) =>
  answerOf(api.POST("/api/v1/promises", { params: once(key), body }));

export const keepPromise = (id: string) =>
  answerOf(api.POST("/api/v1/promises/{id}/kept", { params: at(id) }));

/** Od najnowszych. `before`: najstarszy, który ekran już ma. */
export const fetchComments = (id: string, before: string | undefined) =>
  answerOf(
    api.GET("/api/v1/tasks/cases/{id}/comments", {
      params: { ...at(id), ...(before && { query: { before } }) },
    }),
  );

export const addComment = (id: string, body: Schemas["NewComment"], key: string) =>
  answerOf(
    api.POST("/api/v1/tasks/cases/{id}/comments", { params: { ...at(id), ...once(key) }, body }),
  );
