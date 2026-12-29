import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type Service = Schemas["ServiceWithCost"];
export type Line = Schemas["BusinessLine"];

export const fetchServices = async () =>
  (await answerOf(api.GET("/api/v1/catalog/services"))).services;

export const fetchBundles = async () =>
  (await answerOf(api.GET("/api/v1/catalog/bundles"))).bundles;

const once = (key: string) => ({ header: { "Idempotency-Key": key } });

export const addService = (body: Schemas["NewService"], key: string) =>
  answerOf(api.POST("/api/v1/catalog/services", { params: once(key), body }));

export const changeService = (id: string, body: Schemas["ChangedService"]) =>
  answerOf(api.PUT("/api/v1/catalog/services/{id}", { params: { path: { id } }, body }));

export const setRate = (id: string, body: Schemas["NewRate"], key: string) =>
  answerOf(
    api.POST("/api/v1/catalog/services/{id}/rates", {
      params: { path: { id }, ...once(key) },
      body,
    }),
  );
