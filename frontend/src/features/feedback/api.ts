import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Feedback = components["schemas"]["NewFeedback"];

/** Tak wyglądają adresy naszych ekranów. Innego API nie przyjmie, a uwaga ma dojść mimo to. */
const SCREEN = /^\/(?!\/)[A-Za-z0-9/_-]{0,199}$/;
const UNKNOWN_SCREEN = "/nieznany-adres";

export const sendFeedback = ({ key, screen, text }: Feedback & { key: string }) =>
  answerOf(
    api.POST("/api/v1/feedback", {
      params: { header: { "Idempotency-Key": key } },
      body: { screen: SCREEN.test(screen) ? screen : UNKNOWN_SCREEN, text },
    }),
  );
