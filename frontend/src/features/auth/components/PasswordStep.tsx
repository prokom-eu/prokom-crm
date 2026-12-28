"use client";

import { useMutation } from "@tanstack/react-query";
import { Eye, EyeOff } from "lucide-react";
import { type SubmitEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/shared/ui/Button";
import { Field } from "@/shared/ui/Field";
import { useIsReady } from "@/shared/useIsReady";

import { givePassword } from "../api";
import type { Session } from "../server";
import { texts } from "../texts";
import { ErrorNote } from "./ErrorNote";
import { StepHeading } from "./StepHeading";

interface Props {
  notice?: string | undefined;
  /** Powrót z następnego kroku: fokus nie może zostać na przycisku, którego już nie ma. */
  isReturn: boolean;
  onDone: (session: Session) => void;
}

export function PasswordStep({ notice, isReturn, onDone }: Props) {
  const isReady = useIsReady();
  const [isVisible, setIsVisible] = useState(false);
  const email = useRef<HTMLInputElement>(null);
  const password = useRef<HTMLInputElement>(null);
  const { mutate, isPending, error } = useMutation({
    mutationFn: givePassword,
    onSuccess: onDone,
    onError: () => password.current?.focus(),
  });
  useEffect(() => {
    if (isReturn) email.current?.focus();
  }, [isReturn]);

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    mutate({ email: email.current?.value ?? "", password: password.current?.value ?? "" });
  };
  const Icon = isVisible ? EyeOff : Eye;

  return (
    <form onSubmit={submit} className="flex flex-col gap-5">
      <StepHeading title={texts.password.title} lead={texts.password.lead} notice={notice} />
      <Field
        ref={email}
        label={texts.password.email}
        type="email"
        autoComplete="username"
        required
      />
      <Field
        ref={password}
        label={texts.password.password}
        type={isVisible ? "text" : "password"}
        autoComplete="current-password"
        required
        aside={
          <Button
            tone="neutral"
            size="field"
            aria-label={isVisible ? texts.password.hide : texts.password.show}
            onClick={() => {
              setIsVisible(!isVisible);
            }}
          >
            <Icon aria-hidden className="size-5" />
          </Button>
        }
      />
      <ErrorNote error={error} />
      <Button
        type="submit"
        size="large"
        wide
        busy={isPending}
        // why: zanim ruszą skrypty, przeglądarka wysłałaby formularz sama i skasowała wpisany tekst.
        disabled={!isReady}
        className="disabled:opacity-100"
      >
        {texts.password.submit}
      </Button>
    </form>
  );
}
