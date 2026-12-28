"use client";

import { useMutation } from "@tanstack/react-query";
import { Fingerprint } from "lucide-react";
import { useState } from "react";

import { Button } from "@/shared/ui/Button";

import { giveCode, givePasskey, giveRecoveryCode } from "../api";
import { isLoggedOut } from "../lib/advice";
import type { Session } from "../server";
import { texts } from "../texts";
import { CodeForm } from "./CodeForm";

interface Props {
  methods: Session["methods"];
  submitLabel: string;
  onDone: () => void;
  /** Serwer nie pamięta już, kto podał hasło. */
  onLoggedOut?: () => void;
}

/** Drugi składnik na trzy sposoby. Ten sam przy logowaniu i przy potwierdzaniu czynności. */
export function SecondFactor({ methods, submitLabel, onDone, onLoggedOut }: Props) {
  const [kind, setKind] = useState<"phone" | "recovery">("phone");
  const { mutate, reset, isPending, error } = useMutation({
    mutationFn: (answer: () => Promise<Session>) => answer(),
    onSuccess: onDone,
    onError: (refusal) => {
      if (isLoggedOut(refusal)) onLoggedOut?.();
    },
  });
  const isPhone = kind === "phone";

  return (
    <div className="flex flex-col gap-4">
      <CodeForm
        kind={kind}
        submitLabel={submitLabel}
        isBusy={isPending}
        error={error}
        onSubmit={(code) => {
          mutate(() => (isPhone ? giveCode(code) : giveRecoveryCode(code)));
        }}
      />
      {methods.includes("passkey") && (
        <>
          <p className="flex items-center gap-3.5 text-ink-muted before:h-px before:flex-1 before:bg-hairline after:h-px after:flex-1 after:bg-hairline">
            {texts.code.or}
          </p>
          <Button
            tone="neutral"
            size="large"
            wide
            onClick={() => {
              if (!isPending) mutate(givePasskey);
            }}
          >
            <Fingerprint aria-hidden className="size-5" />
            {texts.code.passkey}
          </Button>
        </>
      )}
      {methods.includes("recovery_code") && (
        <Button
          tone="quiet"
          wide
          onClick={() => {
            reset();
            setKind(isPhone ? "recovery" : "phone");
          }}
        >
          {isPhone ? texts.code.useRecovery : texts.code.usePhone}
        </Button>
      )}
    </div>
  );
}
