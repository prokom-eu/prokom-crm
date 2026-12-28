import { createPasskey } from "@/features/auth/lib/passkeys";
import { api } from "@/shared/api/client";
import { answerOf } from "@/shared/api/problem";

export const fetchMe = () => answerOf(api.GET("/api/v1/auth/me"));

export const fetchPasskeys = () => answerOf(api.GET("/api/v1/auth/passkeys"));

export async function addPasskey(name: string) {
  const options = await answerOf(api.POST("/api/v1/auth/passkeys/options"));
  const credential = await createPasskey(options);
  return answerOf(api.POST("/api/v1/auth/passkeys", { body: { name, credential } }));
}

export const removePasskey = (id: string) =>
  answerOf(api.DELETE("/api/v1/auth/passkeys/{id}", { params: { path: { id } } }));

export const renewRecoveryCodes = () => answerOf(api.POST("/api/v1/auth/recovery-codes"));
