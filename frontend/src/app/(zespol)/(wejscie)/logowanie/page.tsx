import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { LoginFlow } from "@/features/auth/components/LoginFlow";
import { LoginScreen } from "@/features/auth/components/LoginScreen";
import { safeReturn, SESSION_ENDED } from "@/features/auth/lib/addresses";
import { NOBODY, readSession } from "@/features/auth/server";

export const metadata: Metadata = { title: "Logowanie · PRO-KOM System" };

interface Props {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

export default async function LoginPage({ searchParams }: Props) {
  const { powrot, powod } = await searchParams;
  const returnTo = safeReturn(typeof powrot === "string" ? powrot : undefined);
  const session = (await readSession()) ?? NOBODY;
  if (session.state === "logged_in") redirect(returnTo);
  return (
    <LoginScreen>
      <LoginFlow session={session} returnTo={returnTo} sessionEnded={powod === SESSION_ENDED} />
    </LoginScreen>
  );
}
