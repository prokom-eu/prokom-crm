import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type Service = Schemas["ServiceWithCost"];
export type Line = Schemas["BusinessLine"];
export type ProductRow = Schemas["ProductRow"];
export type Product = Schemas["ProductWithPrices"];
export type PurchasePrice = Schemas["PurchasePrice"];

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

/** `after` to ostatni produkt, który ekran już ma. */
export const fetchProducts = (text: string, after?: string) =>
  answerOf(
    api.GET("/api/v1/catalog/products", {
      params: { query: { ...(text && { text }), ...(after && { after }) } },
    }),
  );

export const fetchProduct = (id: string) =>
  answerOf(api.GET("/api/v1/catalog/products/{id}", { params: { path: { id } } }));

export const addProduct = (body: Schemas["ProductData"], key: string) =>
  answerOf(api.POST("/api/v1/catalog/products", { params: once(key), body }));

export const changeProduct = (id: string, body: Schemas["ChangedProduct"]) =>
  answerOf(api.PUT("/api/v1/catalog/products/{id}", { params: { path: { id } }, body }));

export const addPrice = (id: string, body: Schemas["Price"], key: string) =>
  answerOf(
    api.POST("/api/v1/catalog/products/{id}/prices", {
      params: { path: { id }, ...once(key) },
      body,
    }),
  );
