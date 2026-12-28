import { api } from "@/shared/api/client";
import { answerOf, ApiProblem } from "@/shared/api/problem";
import type { components } from "@/shared/api/schema";

import { answerWithPasskey, PasskeyRefused } from "./lib/passkeys";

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
  try {
    return await answerOf(api.POST("/api/v1/auth/second-factor/passkey", { body: { credential } }));
  } catch (error) {
    // why: ten sam kod odmowy dostaje zły kod z telefonu, a rada jest inna.
    const isRefused = error instanceof ApiProblem && error.code === "invalid_second_factor";
    throw isRefused ? new PasskeyRefused("Passkey was refused", { cause: error }) : error;
  }
}

export const beginEnrollment = () => answerOf(api.POST("/api/v1/auth/enrollment/totp"));

export const confirmEnrollment = (code: string) =>
  answerOf(api.POST("/api/v1/auth/enrollment/totp/confirm", { body: { code } }));

export const logOut = () => answerOf(api.POST("/api/v1/auth/logout"));
