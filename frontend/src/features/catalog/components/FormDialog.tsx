"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

import { adviceForCatalog, isConflict } from "../lib/advice";
import { texts } from "../texts";

/** Odczytuje pole formularza po nazwie; pole, którego nie ma, jest puste. */
export type Read = (name: string) => string;
/** Co poprawić w polu, według nazwy z API, np. `service.name`. */
export type Mistake = (name: string) => string | undefined;

interface Props<Item, Answer> {
  title: string;
  text?: string;
  trigger: ReactNode;
  submit: string;
  done: string | ((read: Read) => string);
  /** Co zmieniamy. Formularz trzyma stan z chwili otwarcia razem z jego wersją. */
  item: Item;
  save: (read: Read, key: string, item: Item) => Promise<Answer>;
  onSaved?: (read: Read, answer: Answer) => void;
  children: (mistake: Mistake, item: Item) => ReactNode;
}

/** Okno z formularzem, który zmienia katalog albo cennik. */
export function FormDialog<Item, Answer>(props: Props<Item, Answer>) {
  const { title, text, trigger, submit, done, item, save, onSaved, children } = props;
  const client = useQueryClient();
  const toast = useToast();
  const { keyOf, forget } = useRequestKey();
  const [isOpen, setIsOpen] = useState(false);
  // why: lista odświeża się pod otwartym oknem. Nowa wersja ze starym tekstem skasowałaby
  // cudzą zmianę, więc świeże dane wchodzą tylko przy otwarciu albo na życzenie.
  const [opened, setOpened] = useState({ item, times: 0 });
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.catalog });
  const { mutate, reset, isPending, error } = useMutation({
    mutationFn: (read: Read & { content: string }) => save(read, keyOf(read.content), opened.item),
    onSuccess: async (answer, read) => {
      forget();
      // why: okno otwarte zaraz potem wzięłoby starą wersję i dostało fałszywy konflikt.
      await refresh();
      setIsOpen(false);
      onSaved?.(read, answer);
      toast.show(typeof done === "string" ? done : done(read));
    },
    onError: (problem) => (isConflict(problem) ? refresh() : undefined),
  });
  const start = () => {
    reset();
    setOpened(({ times }) => ({ item, times: times + 1 }));
  };
  const send = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    mutate(readerOf(event.currentTarget));
  };
  // Bez świeżych danych przycisk skasowałby wpisany tekst i niczego nie dał.
  const canReload = isConflict(error) && !isPending && item !== opened.item;
  const mistakes = error instanceof ApiProblem ? error.errors : {};
  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        // why: zamknięcie w trakcie zapisu ukryłoby, że się nie udał.
        if (isPending) return;
        start();
        setIsOpen(open);
      }}
      title={title}
      {...(text ? { text } : {})}
      trigger={trigger}
    >
      <form key={opened.times} onSubmit={send} className="flex flex-col gap-4">
        {children((name) => mistakes[name]?.join(" "), opened.item)}
        <ErrorNote error={error} advice={adviceForCatalog} />
        {canReload && (
          <Button tone="neutral" onClick={start}>
            {texts.form.reload}
          </Button>
        )}
        <Button type="submit" busy={isPending}>
          {submit}
        </Button>
      </form>
    </Dialog>
  );
}

function readerOf(form: HTMLFormElement) {
  // why: formularz nie ma plików, a tylko one nie są tekstem.
  const entries = [...new FormData(form)].map(
    ([name, value]) => [name, typeof value === "string" ? value.trim() : ""] as const,
  );
  const values = new Map(entries);
  const read = (name: string) => values.get(name) ?? "";
  return Object.assign(read, { content: JSON.stringify(entries) });
}
