import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type Case = Schemas["Case"];
export type CaseRow = Schemas["CaseRow"];
export type CaseSearch = Schemas["CaseSearch"];
export type CaseSource = Schemas["CaseSource"];
export type CaseState = Schemas["CaseState"];
export type Choices = Schemas["CaseChoices"];
export type GateRule = Schemas["GateRule"];
export type Process = Schemas["Process"];
export type SavedView = Schemas["SavedView"];
export type Stage = Schemas["Stage"];

const at = (id: string) => ({ path: { id } });

/** Pytanie idzie w treści, a nie w adresie, żeby szukany tekst nie został w logach. */
export const searchCases = (body: CaseSearch) =>
  answerOf(api.POST("/api/v1/cases/search", { body }));

export const fetchChoices = () => answerOf(api.GET("/api/v1/cases/choices"));

export const addCase = (body: Schemas["NewCase"], key: string) =>
  answerOf(api.POST("/api/v1/cases", { params: { header: { "Idempotency-Key": key } }, body }));

export const takeCase = (id: string) =>
  answerOf(api.POST("/api/v1/cases/{id}/take", { params: at(id) }));

export const changeStage = (id: string, body: Schemas["ChangedStage"]) =>
  answerOf(api.PUT("/api/v1/cases/{id}/stage", { params: at(id), body }));

export const fetchCase = (id: string) =>
  answerOf(api.GET("/api/v1/cases/{id}", { params: at(id) }));

export const changeCase = (id: string, body: Schemas["ChangedCase"]) =>
  answerOf(api.PUT("/api/v1/cases/{id}", { params: at(id), body }));

export const fetchOwners = async () => (await answerOf(api.GET("/api/v1/cases/owners"))).owners;

export const giveCase = (id: string, owner_id: string) =>
  answerOf(api.PUT("/api/v1/cases/{id}/owner", { params: at(id), body: { owner_id } }));

export const changeNextStep = (id: string, body: Schemas["ChangedNextStep"]) =>
  answerOf(api.PUT("/api/v1/cases/{id}/next-step", { params: at(id), body }));

/** Klient dostał pierwszą odpowiedź, właśnie teraz. */
export const answerCase = (id: string) =>
  answerOf(api.POST("/api/v1/cases/{id}/answer", { params: at(id), body: {} }));

export const closeCase = (id: string, body: Schemas["Closing"]) =>
  answerOf(api.POST("/api/v1/cases/{id}/close", { params: at(id), body }));

export const reopenCase = (id: string, body: Schemas["Reopening"]) =>
  answerOf(api.POST("/api/v1/cases/{id}/reopen", { params: at(id), body }));

export const fetchViews = async () => (await answerOf(api.GET("/api/v1/cases/views"))).views;

/** Ta sama nazwa zastępuje widok. */
export const saveView = (body: Schemas["NewSavedView"]) =>
  answerOf(api.PUT("/api/v1/cases/views", { body }));

export const removeView = (id: string) =>
  answerOf(api.DELETE("/api/v1/cases/views/{id}", { params: at(id) }));
