"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";

import { Button } from "@/shared/ui/Button";

import { texts } from "../texts";

export function RecoveryCodes({ codes }: { codes: string[] }) {
  const [isCopied, setIsCopied] = useState<boolean>();
  const Icon = isCopied ? Check : Copy;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(codes.join("\n"));
      setIsCopied(true);
    } catch {
      setIsCopied(false);
    }
  };
  return (
    <div className="flex flex-col gap-4">
      <ul
        aria-label={texts.recovery.list}
        className="grid grid-cols-1 gap-x-6 gap-y-2 rounded-row bg-neutral p-5 font-name tabular-nums tablet:grid-cols-2"
      >
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ul>
      <Button
        tone="neutral"
        onClick={() => {
          void copy();
        }}
      >
        <Icon aria-hidden className="size-5" />
        <span aria-live="polite">{isCopied ? texts.recovery.copied : texts.recovery.copy}</span>
      </Button>
      {isCopied === false && <p role="alert">{texts.recovery.notCopied}</p>}
    </div>
  );
}
