"use client";

import { useMutation } from "@tanstack/react-query";
import { type SubmitEvent, useRef } from "react";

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

export function FeedbackDialog({ screen, open, onOpenChange }: Props) {
  return (
    <Dialog title={texts.title} text={texts.text} open={open} onOpenChange={onOpenChange}>
      <FeedbackForm
        screen={screen}
        onSent={() => {
          onOpenChange(false);
        }}
      />
    </Dialog>
  );
}

function FeedbackForm({ screen, onSent }: { screen: string; onSent: () => void }) {
  const toast = useToast();
  const field = useRef<HTMLTextAreaElement>(null);
  const last = useRef({ text: "", key: "" });
  const { mutate, isPending, error } = useMutation({
    mutationFn: sendFeedback,
    onSuccess: () => {
      onSent();
      toast.show(texts.thanks);
    },
  });
  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = field.current?.value.trim() ?? "";
    // why: ponowienie tej samej uwagi ma ten sam klucz, więc serwer nie zapisze jej dwa razy.
    if (text !== last.current.text) last.current = { text, key: crypto.randomUUID() };
    mutate({ screen, text, key: last.current.key });
  };
  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <TextArea ref={field} label={texts.label} hint={texts.hint} maxLength={LONGEST} required />
      <ErrorNote error={error} />
      <Button type="submit" busy={isPending}>
        {texts.submit}
      </Button>
    </form>
  );
}
