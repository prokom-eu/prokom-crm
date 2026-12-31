import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

export type Message = components["schemas"]["Notification"];

export const fetchInbox = () => answerOf(api.GET("/api/v1/notifications"));

export const markRead = (ids: string[]) =>
  answerOf(api.POST("/api/v1/notifications/read", { body: { ids } }));
