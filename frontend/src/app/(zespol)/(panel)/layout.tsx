import { headers } from "next/headers";
import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { ConfirmationProvider } from "@/features/auth/components/ConfirmationProvider";
import { SystemUnavailable } from "@/features/auth/components/SystemUnavailable";
import { loginAddress, START } from "@/features/auth/lib/addresses";
import { readSession } from "@/features/auth/server";
import { Shell } from "@/features/shell/components/Shell";
import { PAGE_ADDRESS } from "@/shared/navigation";

/** Wejście do panelu. Danych i tak pilnuje API; tu chodzi o to, żeby pokazać właściwy ekran. */
export default async function PanelLayout({ children }: { children: ReactNode }) {
  const session = await readSession();
  if (session === null) return <SystemUnavailable />;
  if (session.state !== "logged_in") {
    redirect(loginAddress((await headers()).get(PAGE_ADDRESS) ?? START));
  }
  return (
    <ConfirmationProvider>
      <Shell>{children}</Shell>
    </ConfirmationProvider>
  );
}
