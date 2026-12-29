"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { adviceFor } from "@/features/auth/lib/advice";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

/** Odczytuje pole formularza po nazwie; pole, którego nie ma, jest puste. */
export type Read = (name: string) => string;
/** Co poprawić w polu, według nazwy z API, np. `service.name`. */
export type Mistake = (name: string) => string | undefined;

interface Props {
  title: string;
  text?: string;
  trigger: ReactNode;
  submit: string;
  done: string;
  save: (read: Read, key: string) => Promise<unknown>;
  children: (mistake: Mistake) => ReactNode;
}

/** Okno z formularzem, który zmienia cennik. */
export function FormDialog({ title, text, trigger, submit, done, save, children }: Props) {
  const client = useQueryClient();
  const toast = useToast();
  const keyOf = useRequestKey();
  const [isOpen, setIsOpen] = useState(false);
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.catalog });
  const { mutate, reset, isPending, error } = useMutation({
    mutationFn: (read: Map<string, string>) =>
      save((name) => read.get(name) ?? "", keyOf(JSON.stringify([...read]))),
    onSuccess: () => {
      setIsOpen(false);
      toast.show(done);
      return refresh();
    },
    // why: ktoś zmienił to wcześniej, więc następna próba ma ruszyć z jego wersji.
    onError: (problem) => (isConflict(problem) ? refresh() : undefined),
  });
  const send = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    // why: formularz nie ma plików, a tylko one nie są tekstem.
    const entries = [...new FormData(event.currentTarget)].map(
      ([name, value]) => [name, typeof value === "string" ? value.trim() : ""] as const,
    );
    mutate(new Map(entries));
  };
  const mistakes = error instanceof ApiProblem ? error.errors : {};
  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        reset();
        setIsOpen(open);
      }}
      title={title}
      {...(text ? { text } : {})}
      trigger={trigger}
    >
      <form onSubmit={send} className="flex flex-col gap-4">
        {children((name) => mistakes[name]?.join(" "))}
        <ErrorNote error={error} advice={adviceForCatalog} />
        <Button type="submit" busy={isPending}>
          {submit}
        </Button>
      </form>
    </Dialog>
  );
}

const isConflict = (error: Error) => error instanceof ApiProblem && error.status === 409;

/** Reguły katalogu serwer tłumaczy sam, pełnym zdaniem. */
function adviceForCatalog(error: Error): string {
  const isRule =
    error instanceof ApiProblem &&
    [400, 403, 409].includes(error.status) &&
    error.code !== "invalid" &&
    error.message;
  return isRule ? error.message : adviceFor(error);
}
