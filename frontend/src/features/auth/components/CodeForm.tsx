"use client";

import { type ReactNode, type SubmitEvent, useEffect, useRef } from "react";

import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";

import { isWrongCode } from "../lib/advice";
import { texts } from "../texts";
import { ErrorNote } from "./ErrorNote";

interface Props {
  kind: "phone" | "recovery";
  submitLabel: string;
  isBusy: boolean;
  error: Error | null;
  onSubmit: (code: string) => void;
  children?: ReactNode;
}

/** Jedno pole na kod: z telefonu albo zapasowy. */
export function CodeForm({ kind, submitLabel, isBusy, error, onSubmit, children }: Props) {
  const field = useRef<HTMLInputElement>(null);
  const isPhone = kind === "phone";
  const wrongCode = isPhone ? texts.advice.code : texts.advice.recoveryCode;

  // Przy wejściu i po każdej odmowie: puste pole, gotowe na następny kod.
  useEffect(() => {
    if (!field.current) return;
    field.current.value = "";
    field.current.focus();
  }, [error, kind]);

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    const code = field.current?.value.trim() ?? "";
    onSubmit(isPhone ? code.replaceAll(/\s/g, "") : code);
  };

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field
        ref={field}
        key={kind}
        code={isPhone}
        label={isPhone ? texts.code.label : texts.code.recoveryLabel}
        hint={isPhone ? undefined : texts.code.recoveryHint}
        error={isWrongCode(error) ? wrongCode : undefined}
        inputMode={isPhone ? "numeric" : "text"}
        autoComplete={isPhone ? "one-time-code" : "off"}
        autoCapitalize="characters"
        maxLength={30}
        required
      />
      <ErrorNote error={isWrongCode(error) ? null : error} />
      <Button type="submit" size="large" wide busy={isBusy}>
        {submitLabel}
      </Button>
      {children}
    </form>
  );
}
