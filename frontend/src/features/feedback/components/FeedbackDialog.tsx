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

export function FeedbackDialog({ screen, open, onOpenChange }: Props) {
  // why: zamknięcie okna przez pomyłkę nie kasuje tego, co ktoś napisał.
  const [draft, setDraft] = useState("");
  return (
    <Dialog title={texts.title} text={texts.text} open={open} onOpenChange={onOpenChange}>
      <FeedbackForm
        screen={screen}
        draft={draft}
        onWrite={setDraft}
        onSent={() => {
          setDraft("");
          onOpenChange(false);
        }}
      />
    </Dialog>
  );
}

interface FormProps {
  screen: string;
  draft: string;
  onWrite: (text: string) => void;
  onSent: () => void;
}

function FeedbackForm({ screen, draft, onWrite, onSent }: FormProps) {
  const toast = useToast();
  const last = useRef({ content: "", key: "" });
  const { mutate, isPending, error } = useMutation({
    mutationFn: sendFeedback,
    onSuccess: () => {
      onSent();
      toast.show(texts.thanks);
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
    <form onSubmit={submit} className="flex flex-col gap-4">
      <TextArea
        label={texts.label}
        hint={texts.hint}
        maxLength={LONGEST}
        required
        value={draft}
        onChange={(event) => {
          onWrite(event.target.value);
        }}
      />
      <ErrorNote error={error} />
      <Button type="submit" busy={isPending}>
        {texts.submit}
      </Button>
    </form>
  );
}
