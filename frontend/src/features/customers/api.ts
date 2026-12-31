import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Schemas = components["schemas"];
export type CustomerRow = Schemas["CustomerRow"];
export type Customer = Schemas["Customer"];
export type CardData = Schemas["CardData"];
export type Person = Schemas["Person"];
export type Consent = Schemas["Consent"];
export type Address = Schemas["Address"];
export type Happened = Schemas["Happened"];
export type DuplicatePair = Schemas["DuplicatePair"];
export type Takeable = Schemas["TakenEnum"];
export type Search = Schemas["Search"];
export type Owner = Schemas["PossibleOwner"];

const once = (key: string) => ({ header: { "Idempotency-Key": key } });
const at = (id: string) => ({ path: { id } });

/** Pytanie idzie w treści, a nie w adresie, żeby telefon klienta nie został w logach. */
export const searchCustomers = (body: Search) =>
  answerOf(api.POST("/api/v1/customers/search", { body }));

export const fetchCustomer = (id: string) =>
  answerOf(api.GET("/api/v1/customers/{id}", { params: at(id) }));

/** `before` to najstarsze zdarzenie, które ekran już ma. */
export const fetchTimeline = (id: string, before?: string) =>
  answerOf(
    api.GET("/api/v1/customers/{id}/timeline", {
      params: { ...at(id), query: before ? { before } : {} },
    }),
  );

export const fetchOwners = async () => (await answerOf(api.GET("/api/v1/customers/owners"))).owners;

export const fetchDuplicates = (customer?: string) =>
  answerOf(
    api.GET("/api/v1/customers/duplicates", { params: { query: customer ? { customer } : {} } }),
  );

export const addCustomer = (body: Schemas["NewCustomer"], key: string) =>
  answerOf(api.POST("/api/v1/customers", { params: once(key), body }));

export const changeCustomer = (id: string, body: Schemas["ChangedCustomer"]) =>
  answerOf(api.PUT("/api/v1/customers/{id}", { params: at(id), body }));

export const changeOwner = (id: string, owner_id: string) =>
  answerOf(api.PUT("/api/v1/customers/{id}/owner", { params: at(id), body: { owner_id } }));

export const archiveCustomer = (id: string) =>
  answerOf(api.POST("/api/v1/customers/{id}/archive", { params: at(id) }));

export const addPerson = (id: string, body: Schemas["PersonData"], key: string) =>
  answerOf(
    api.POST("/api/v1/customers/{id}/people", { params: { ...at(id), ...once(key) }, body }),
  );

export const changePerson = (id: string, body: Schemas["ChangedPerson"]) =>
  answerOf(api.PUT("/api/v1/customers/people/{id}", { params: at(id), body }));

export const addAddress = (id: string, body: Schemas["AddressData"], key: string) =>
  answerOf(
    api.POST("/api/v1/customers/{id}/addresses", { params: { ...at(id), ...once(key) }, body }),
  );

export const changeAddress = (id: string, body: Schemas["ChangedAddress"]) =>
  answerOf(api.PUT("/api/v1/customers/addresses/{id}", { params: at(id), body }));

export const removeAddress = (id: string, body: Schemas["RemovedAddress"]) =>
  answerOf(api.POST("/api/v1/customers/addresses/{id}/remove", { params: at(id), body }));

export const giveConsent = (person: string, body: Schemas["ConsentData"], key: string) =>
  answerOf(
    api.POST("/api/v1/customers/people/{id}/consents", {
      params: { ...at(person), ...once(key) },
      body,
    }),
  );

export const withdrawConsent = (id: string) =>
  answerOf(api.DELETE("/api/v1/customers/consents/{id}", { params: at(id) }));

export const mergeInto = (id: string, body: Schemas["Merge"], key: string) =>
  answerOf(api.POST("/api/v1/customers/{id}/merge", { params: { ...at(id), ...once(key) }, body }));

export const undoMerge = (id: string) =>
  answerOf(api.DELETE("/api/v1/customers/merges/{id}", { params: at(id) }));

export const dismissPair = (id: string) =>
  answerOf(api.POST("/api/v1/customers/duplicates/{id}/dismiss", { params: at(id) }));

/** Ślad na osi czasu, że ktoś dzwoni. Czy klient odebrał, system nie wie. */
export const noteCall = (id: string, key: string) =>
  answerOf(
    api.POST("/api/v1/customers/{id}/calls", {
      params: { path: { id }, header: { "Idempotency-Key": key } },
      // why: zaraz potem otwiera się telefon i przeglądarka może przerwać zwykłe zapytanie.
      keepalive: true,
    }),
  );
