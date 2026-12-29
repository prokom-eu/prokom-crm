"use client";

import { useMutation } from "@tanstack/react-query";
import { type SubmitEvent, useRef, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { TextArea } from "@/shared/ui/TextArea";
import { useToast } from "@/shared/ui/Toast";

import { sendFeedback } from "../api";
import { texts } from "../texts";

const LONGEST = 2000;

interface Props {
  /** Sama ścieżka: w parametrach adresu bywa to, czego ktoś szukał (docs/05, Uwagi). */
  screen: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/** Stale zamontowane: zamknięcie okna nie gubi szkicu, trwającej wysyłki ani jej klucza. */
export function FeedbackDialog({ screen, open, onOpenChange }: Props) {
  const toast = useToast();
  const [draft, setDraft] = useState("");
  const current = useRef("");
  const last = useRef({ content: "", key: "" });
  const write = (text: string) => {
    current.current = text;
    setDraft(text);
  };
  const { mutate, isPending, error } = useMutation({
    mutationFn: sendFeedback,
    onSuccess: (_answer, { text }) => {
      toast.show(texts.thanks);
      // why: ktoś mógł zacząć pisać następną uwagę, zanim przyszła odpowiedź.
      if (current.current.trim() !== text) return;
      write("");
      onOpenChange(false);
    },
  });
  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text) return;
    // why: ponowienie tej samej uwagi ma ten sam klucz, więc serwer nie zapisze jej dwa razy.
    const content = `${screen} ${text}`;
    if (content !== last.current.content) last.current = { content, key: crypto.randomUUID() };
    mutate({ screen, text, key: last.current.key });
  };
  return (
    <Dialog title={texts.title} text={texts.text} open={open} onOpenChange={onOpenChange}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <TextArea
          label={texts.label}
          hint={texts.hint}
          maxLength={LONGEST}
          required
          value={draft}
          onChange={(event) => {
            write(event.target.value);
          }}
        />
        <ErrorNote error={error} />
        <Button type="submit" busy={isPending}>
          {texts.submit}
        </Button>
      </form>
    </Dialog>
  );
}
