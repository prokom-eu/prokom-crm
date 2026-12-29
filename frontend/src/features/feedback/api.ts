import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

type Feedback = components["schemas"]["NewFeedback"];

export const sendFeedback = ({ key, ...body }: Feedback & { key: string }) =>
  answerOf(api.POST("/api/v1/feedback", { params: { header: { "Idempotency-Key": key } }, body }));
