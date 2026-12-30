import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type CaseRow = Schemas["CaseRow"];
export type CaseSearch = Schemas["CaseSearch"];
export type CaseSource = Schemas["CaseSource"];
export type CaseState = Schemas["CaseState"];
export type Choices = Schemas["CaseChoices"];
export type GateRule = Schemas["GateRule"];
export type Process = Schemas["Process"];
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
