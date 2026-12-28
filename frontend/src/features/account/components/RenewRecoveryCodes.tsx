"use client";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { RecoveryCodes } from "@/features/auth/components/RecoveryCodes";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";

import { renewRecoveryCodes } from "../api";
import { useSensitiveAction } from "../hooks/useSensitiveAction";
import { texts } from "../texts";

export function RenewRecoveryCodes() {
  const { mutate, isPending, error, data } = useSensitiveAction(renewRecoveryCodes);
  return (
    <Card aria-label={texts.recovery.title} className="flex flex-col gap-4">
      <div>
        <h2 className="text-heading font-bold">{texts.recovery.title}</h2>
        <p className="mt-1.5 text-ink-muted">{texts.recovery.text}</p>
      </div>
      {data && (
        <>
          <p role="status" className="font-name">
            {texts.recovery.saveNow}
          </p>
          <RecoveryCodes codes={data.codes} />
        </>
      )}
      <ErrorNote error={error} />
      <Button
        tone="neutral"
        busy={isPending}
        onClick={() => {
          mutate();
        }}
      >
        {texts.recovery.renew}
      </Button>
    </Card>
  );
}
