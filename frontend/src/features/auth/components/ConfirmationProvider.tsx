"use client";

import { createContext, type ReactNode, useCallback, useContext, useRef, useState } from "react";

import { ApiProblem } from "@/shared/api/problem";
import { Dialog } from "@/shared/ui/Dialog";

import { fetchSession } from "../api";
import type { Session } from "../server";
import { texts } from "../texts";
import { SecondFactor } from "./SecondFactor";

/** Osoba zamknęła okno: czynności nie było i nie ma o czym mówić. */
export class ConfirmationCancelled extends Error {}

type Confirmed = <Result>(action: () => Promise<Result>) => Promise<Result>;

interface Question {
  methods: Session["methods"];
  answer: (isConfirmed: boolean) => void;
}

const ConfirmationContext = createContext<Confirmed | null>(null);

/**
 * Wykonuje czynność, a gdy API każe potwierdzić, że to ta osoba (docs/05 §1), pyta o drugi składnik
 * i wykonuje ją jeszcze raz.
 */
export function useConfirmed(): Confirmed {
  const confirmed = useContext(ConfirmationContext);
  if (!confirmed) throw new Error("useConfirmed needs ConfirmationProvider above it");
  return confirmed;
}

export function ConfirmationProvider({ children }: { children: ReactNode }) {
  const [question, setQuestion] = useState<Question | null>(null);
  // Jedno pytanie dla wszystkich czynności, które zaczęły się naraz.
  const pending = useRef<Promise<boolean> | null>(null);

  const confirmed = useCallback<Confirmed>(async (action) => {
    try {
      return await action();
    } catch (error) {
      if (!needsConfirmation(error)) throw error;
    }
    pending.current ??= ask(setQuestion).finally(() => {
      pending.current = null;
      setQuestion(null);
    });
    if (!(await pending.current)) throw new ConfirmationCancelled();
    return action();
  }, []);

  return (
    <ConfirmationContext value={confirmed}>
      {children}
      {question && (
        <Dialog
          open
          onOpenChange={() => {
            question.answer(false);
          }}
          title={texts.confirmation.title}
          text={texts.confirmation.text}
        >
          <SecondFactor
            methods={question.methods}
            submitLabel={texts.confirmation.submit}
            onDone={() => {
              question.answer(true);
            }}
          />
        </Dialog>
      )}
    </ConfirmationContext>
  );
}

async function ask(show: (question: Question) => void): Promise<boolean> {
  const { methods } = await fetchSession();
  return new Promise((answer) => {
    show({ methods, answer });
  });
}

const needsConfirmation = (error: unknown) =>
  error instanceof ApiProblem && error.code === "confirmation_required";
