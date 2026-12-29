"use client";

import { ErrorNote } from "@/features/auth/components/ErrorNote";

import { useMe } from "../hooks/useMe";
import { texts } from "../texts";
import { LogOut } from "./LogOut";
import { Passkeys } from "./Passkeys";
import { RenewRecoveryCodes } from "./RenewRecoveryCodes";

export function AccountScreen() {
  const { data: me, error } = useMe();
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0 wrap-anywhere">
          <h1 className="text-screen leading-none font-bold">{texts.title}</h1>
          <p className="mt-3 min-h-7 text-lead text-ink-muted">
            {me && `${me.full_name}, ${me.email}`}
          </p>
        </div>
        <LogOut />
      </div>
      <ErrorNote error={error} />
      <div className="grid max-w-250 items-start gap-5 desktop:grid-cols-2">
        <Passkeys />
        <RenewRecoveryCodes />
      </div>
    </main>
  );
}
