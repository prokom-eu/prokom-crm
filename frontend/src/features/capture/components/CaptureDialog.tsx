import { type SubmitEvent, useState } from "react";

import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { Field } from "@/shared/ui/Field";
import { Switch } from "@/shared/ui/Switch";
import { TextArea } from "@/shared/ui/TextArea";
import { useToast } from "@/shared/ui/Toast";

import { EMPTY, type Form, LONGEST_TEXT, problemOf } from "../lib/capture";
import type { Queue } from "../lib/queue";
import { texts } from "../texts";
import { Photos } from "./Photos";

// why: pierwsze dotknięcie otwiera okno, a drugie ma już pisać.
const focusIt = (element: HTMLElement | null) => element?.focus();

interface Props {
  queue: Queue;
  personId: string;
  form: Form;
  onChange: (form: Form) => void;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function CaptureDialog({ queue, personId, form, onChange, open, onOpenChange }: Props) {
  const toast = useToast();
  const [problem, setProblem] = useState<string>();
  const [isSaving, setIsSaving] = useState(false);
  const change = (part: Partial<Form>) => {
    setProblem(undefined);
    onChange({ ...form, ...part });
  };
  const save = async () => {
    const { photos, ...note } = form;
    const captured_at = new Date().toISOString();
    try {
      await queue.add({
        key: crypto.randomUUID(),
        personId,
        note: { ...note, captured_at },
        photos: photos.map((photo) => ({
          key: crypto.randomUUID(),
          name: photo.name,
          content: photo,
        })),
      });
    } catch {
      setProblem(texts.notSaved);
      return;
    }
    onChange(EMPTY);
    onOpenChange(false);
    const saved = navigator.onLine ? texts.saved : texts.savedOnPhone;
    toast.show(queue.current().lasts ? saved : texts.savedForNow);
    void queue.send(personId, { isInBackground: false });
  };
  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    // Dwa szybkie dotknięcia to nadal jeden zapis.
    if (isSaving) return;
    const found = problemOf(form);
    setProblem(found);
    if (found) return;
    setIsSaving(true);
    void save().finally(() => {
      setIsSaving(false);
    });
  };
  return (
    <Dialog
      open={open}
      onOpenChange={(isOpen) => {
        setProblem(undefined);
        onOpenChange(isOpen);
      }}
      title={texts.title}
      text={texts.lead}
    >
      {/* why: dane klientów nie mają zostać w podpowiedziach wspólnego komputera. */}
      <form onSubmit={submit} autoComplete="off" className="flex flex-col gap-4">
        <TextArea
          ref={focusIt}
          label={texts.text}
          hint={texts.textHint}
          maxLength={LONGEST_TEXT}
          value={form.text}
          onChange={(event) => {
            change({ text: event.target.value });
          }}
        />
        <Field
          label={texts.phone}
          type="tel"
          maxLength={50}
          value={form.phone}
          onChange={(event) => {
            change({ phone: event.target.value });
          }}
        />
        <Photos
          photos={form.photos}
          onProblem={setProblem}
          onChange={(photos) => {
            change({ photos });
          }}
        />
        <Switch
          label={texts.waitsToday}
          checked={form.waits_today}
          onChange={(waits_today) => {
            change({ waits_today });
          }}
        />
        {problem && (
          <p role="alert" className="rounded-row bg-danger-bg px-4 py-3 text-danger-text">
            {problem}
          </p>
        )}
        <Button type="submit" size="large" busy={isSaving}>
          {texts.save}
        </Button>
        <p className="text-small text-ink-muted">{texts.enough}</p>
      </form>
    </Dialog>
  );
}
