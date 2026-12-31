import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { noteCall } from "@/features/customers/api";
import { customerAddress } from "@/features/customers/lib/customers";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { addTask, type NewTask, withdrawTask } from "@/features/tasks/api";
import { ProposedTask } from "@/features/tasks/components/ProposedTask";
import { TASKS_EDIT } from "@/features/tasks/permissions";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatWhen } from "@/shared/format";
import { useToast } from "@/shared/ui/Toast";

import type { Proposal } from "../api";
import { type Doing, titleOf } from "../lib/orders";
import { texts } from "../texts";
import { useMay } from "./useMay";

const { orders } = texts;
const SLOW_MS = 700;
const ATTEMPTS = 2;

interface Order {
  /** Jeden na zdanie: ponowienie z okna po utracie odpowiedzi nie doda zadania drugi raz. */
  key: string;
  body: NewTask;
  proposal: Proposal;
  error?: Error;
}

interface Bar {
  text: string;
  write: (text: string) => void;
  go: (address: string) => void;
}

/** Wykonuje to, co pasek zaproponował. Woła zwykłe czynności klocków, własnych nie ma. */
export function useOrders({ text, write, go }: Bar) {
  const client = useQueryClient();
  const toast = useToast();
  const { data: me } = useMe();
  const may = useMay();
  // Kolejka, bo dwa nieudane zapisy to dwa zdania i żadne nie może zniknąć.
  const [toCheck, setToCheck] = useState<(Order & { sentence: string })[]>([]);
  const refresh = () => {
    // why: bez czekania. „Cofnij” ma być od razu, a listy odświeżą się, kiedy zdążą.
    for (const queryKey of [queryKeys.cases, queryKeys.customers])
      void client.invalidateQueries({ queryKey });
  };
  const orderOf = (proposal: Proposal): Order => ({
    key: crypto.randomUUID(),
    proposal,
    body: {
      about: proposal.customer && { customer_id: proposal.customer.id },
      task: {
        title: titleOf(proposal),
        // Niejasnej osoby nie zgadujemy.
        assignee_id:
          proposal.assignee?.id ?? (proposal.needs.includes("assignee") ? "" : (me?.id ?? "")),
        due_at: proposal.at ?? "",
      },
    },
  });
  const check = (order: Order, sentence: string) => {
    setToCheck((others) => [...others, { ...order, sentence }]);
  };

  const withdrawing = useMutation({
    mutationFn: withdrawTask,
    onSuccess: () => {
      toast.show(orders.withdrawn);
      refresh();
    },
    onError: (error, id) => {
      const again = {
        undo: () => {
          withdrawing.mutate(id);
        },
      };
      toast.show(adviceFromServer(error), error instanceof ApiProblem ? {} : again);
    },
  });
  const adding = useMutation({
    mutationFn: ({ body, key }: Order & { sentence: string }) => addTask(body, key),
    onMutate: () =>
      setTimeout(() => {
        toast.show(orders.saving);
      }, SLOW_MS),
    onSettled: (_answer, _error, _order, timer) => {
      clearTimeout(timer);
    },
    onSuccess: ({ id }, { body: { task } }) => {
      toast.show(orders.added(task.title, formatWhen(task.due_at)), {
        undo: () => {
          withdrawing.mutate(id);
        },
      });
      refresh();
    },
    onError: (error, { sentence, ...order }) => {
      check({ ...order, error }, sentence);
    },
  });
  const noting = useMutation({
    mutationFn: ({ id, key }: { id: string; key: string }) => noteCall(id, key),
    retry: (failures, error) => !(error instanceof ApiProblem) && failures < ATTEMPTS,
    onSuccess: refresh,
    onError: () => {
      toast.show(orders.notNoted);
    },
  });

  const doing: Doing = {
    canAdd: may(TASKS_EDIT, "/zadania"),
    add: (proposal) => {
      adding.mutate({ ...orderOf(proposal), sentence: text });
    },
    check: (proposal) => {
      check(orderOf(proposal), text);
    },
    call: (id, number) => {
      // why: najpierw ślad, bo telefon zaraz uśpi stronę.
      noting.mutate({ id, key: crypto.randomUUID() });
      window.location.assign(`tel:${number}`);
    },
    openCustomer: (id) => {
      go(customerAddress(id));
    },
    copy: (amount) => {
      navigator.clipboard.writeText(amount).then(
        () => {
          toast.show(orders.copied);
        },
        () => {
          toast.show(orders.notCopied);
        },
      );
    },
  };
  const [first] = toCheck;
  const dialog = first && (
    <ProposedTask
      key={first.key}
      order={first}
      customer={first.proposal.customer}
      error={first.error}
      onClose={() => {
        setToCheck(([, ...others]) => others);
        // Zamknięte bez zapisu: zdanie wraca do pola.
        write(first.sentence);
      }}
      onSaved={() => {
        write("");
      }}
    />
  );
  return { doing, dialog };
}
