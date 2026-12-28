import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

import { answerWithPasskey } from "./lib/passkeys";

type Login = components["schemas"]["Login"];

export const fetchSession = () => answerOf(api.GET("/api/v1/auth/session"));

export async function givePassword(body: Login) {
  // why: to pytanie ustawia token CSRF, bez którego API odrzuca każdą zmianę, także logowanie.
  await fetchSession();
  return answerOf(api.POST("/api/v1/auth/login", { body }));
}

export const giveCode = (code: string) =>
  answerOf(api.POST("/api/v1/auth/second-factor/totp", { body: { code } }));

export const giveRecoveryCode = (code: string) =>
  answerOf(api.POST("/api/v1/auth/second-factor/recovery-code", { body: { code } }));

export async function givePasskey() {
  const options = await answerOf(api.POST("/api/v1/auth/second-factor/passkey/options"));
  const credential = await answerWithPasskey(options);
  return answerOf(api.POST("/api/v1/auth/second-factor/passkey", { body: { credential } }));
}

export const beginEnrollment = () => answerOf(api.POST("/api/v1/auth/enrollment/totp"));

export const confirmEnrollment = (code: string) =>
  answerOf(api.POST("/api/v1/auth/enrollment/totp/confirm", { body: { code } }));

export const logOut = () => answerOf(api.POST("/api/v1/auth/logout"));
