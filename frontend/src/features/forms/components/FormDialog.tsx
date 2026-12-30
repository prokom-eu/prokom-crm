"use client";

import { type QueryKey, useIsMutating, useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { ApiProblem } from "@/shared/api/problem";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { Skeleton } from "@/shared/ui/Skeleton";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

import { adviceFromServer, isConflict, isOutdated } from "../lib/advice";
import { type Read, readerOf } from "../lib/read";
import { texts } from "../texts";

/** Co poprawić w polu, według nazwy z API, np. `service.name`. */
export type Mistake = (name: string) => string | undefined;

interface Props<Item, Answer> {
  title: string;
  text?: string;
  /** Przycisk, który otwiera okno. Bez niego okno jest otwarte od razu, aż do `onClose`. */
  trigger?: ReactNode;
  onClose?: () => void;
  submit: string;
  done: string | ((read: Read) => string);
  /** Co ma się odświeżyć po zapisie, np. wszystko z katalogu. */
  refreshes: QueryKey;
  /** Co zmieniamy. Formularz trzyma stan z chwili otwarcia razem z jego wersją. */
  item: Item;
  save: (read: Read, key: string, item: Item) => Promise<Answer>;
  onSaved?: (read: Read, answer: Answer) => void;
  children: (mistake: Mistake, item: Item) => ReactNode;
}

/** Okno z formularzem, który coś zapisuje. */
export function FormDialog<Item, Answer>(props: Props<Item, Answer>) {
  const { title, text, trigger, submit, done, refreshes, item, save, onSaved, children } = props;
  const { onClose } = props;
  const client = useQueryClient();
  const toast = useToast();
  const { keyOf, forget } = useRequestKey();
  const [isOpen, setIsOpen] = useState(trigger === undefined);
  // why: lista odświeża się pod otwartym oknem. Nowa wersja ze starym tekstem skasowałaby
  // cudzą zmianę, więc świeże dane wchodzą tylko przy otwarciu albo na życzenie.
  const [opened, setOpened] = useState({ item, times: 0 });
  // why: zapis kliknięty przed chwilą podnosi wersję. Formularz wzięty przed jego końcem
  // dostałby konflikt z samym sobą, więc czeka na świeże dane.
  const isSaving = useIsMutating({ mutationKey: refreshes }) > 0;
  const [isWaiting, setIsWaiting] = useState(isOpen && isSaving);
  if (isWaiting && !isSaving) {
    setIsWaiting(false);
    setOpened(({ times }) => ({ item, times: times + 1 }));
  }
  const refresh = () => client.invalidateQueries({ queryKey: refreshes });
  const { mutate, reset, isPending, error } = useMutation({
    mutationFn: (read: Read & { content: string }) => save(read, keyOf(read.content), opened.item),
    onSuccess: async (answer, read) => {
      forget();
      // why: okno otwarte zaraz potem wzięłoby starą wersję i dostało fałszywy konflikt.
      await refresh();
      setIsOpen(false);
      onClose?.();
      onSaved?.(read, answer);
      toast.show(typeof done === "string" ? done : done(read));
    },
    onError: (problem) => (isOutdated(problem) ? refresh() : undefined),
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
        setIsWaiting(open && isSaving);
        setIsOpen(open);
        if (!open) onClose?.();
      }}
      title={title}
      {...(text ? { text } : {})}
      trigger={trigger}
    >
      {isWaiting ? (
        <Skeleton label={texts.waiting} lines={4} />
      ) : (
        <form
          key={opened.times}
          onSubmit={send}
          className="flex flex-col gap-4"
          // why: dane klientów nie mają zostać w podpowiedziach wspólnego komputera.
          autoComplete="off"
        >
          {children((name) => mistakes[name]?.join(" "), opened.item)}
          <ErrorNote error={error} advice={adviceFromServer} />
          {canReload && (
            <Button tone="neutral" onClick={start}>
              {texts.reload}
            </Button>
          )}
          <Button type="submit" busy={isPending}>
            {submit}
          </Button>
        </form>
      )}
    </Dialog>
  );
}
