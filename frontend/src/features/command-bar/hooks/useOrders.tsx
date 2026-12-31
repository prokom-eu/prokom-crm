import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { noteCall } from "@/features/customers/api";
import { customerAddress } from "@/features/customers/lib/customers";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { addTask, withdrawTask } from "@/features/tasks/api";
import { ProposedTask } from "@/features/tasks/components/ProposedTask";
import { queryKeys } from "@/shared/api/queryKeys";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

import type { Proposal } from "../api";
import { type Doing, titleOf } from "../lib/orders";
import { texts } from "../texts";

const { orders } = texts;

/** Wykonuje to, co pasek zaproponował. Woła zwykłe czynności klocków, własnych nie ma. */
export function useOrders(go: (address: string) => void) {
  const client = useQueryClient();
  const toast = useToast();
  const { data: me } = useMe();
  const { keyOf, forget } = useRequestKey();
  const [checked, setChecked] = useState<{ proposal: Proposal; times: number }>();
  const refresh = () => client.invalidateQueries({ queryKey: queryKeys.cases });
  const check = (proposal: Proposal) => {
    setChecked((last) => ({ proposal, times: (last?.times ?? 0) + 1 }));
  };

  const withdrawing = useMutation({
    mutationFn: withdrawTask,
    onSuccess: async () => {
      await refresh();
      toast.show(orders.withdrawn);
    },
    onError: (error) => {
      toast.show(adviceFromServer(error));
    },
  });
  const adding = useMutation({
    mutationFn: (proposal: Proposal) => {
      const task = {
        title: titleOf(proposal),
        assignee_id: proposal.assignee?.id ?? me?.id ?? "",
        due_at: proposal.at ?? "",
      };
      const about = proposal.customer && { customer_id: proposal.customer.id };
      return addTask({ about, task }, keyOf(JSON.stringify({ about, task })));
    },
    onSuccess: async ({ id }) => {
      forget();
      await refresh();
      toast.show(orders.added, {
        undo: () => {
          withdrawing.mutate(id);
        },
      });
    },
    onError: (error, proposal) => {
      // why: zdania nie ma już w pasku, więc okno trzyma je do poprawienia i ponowienia.
      toast.show(adviceFromServer(error));
      check(proposal);
    },
  });

  const doing: Doing = {
    add: (proposal) => {
      adding.mutate(proposal);
    },
    check,
    call: ({ customer, number }) => {
      window.location.assign(`tel:${number}`);
      if (!customer) return;
      noteCall(customer.id, crypto.randomUUID())
        .then(() => client.invalidateQueries({ queryKey: queryKeys.customers }))
        .catch(() => {
          toast.show(orders.notNoted);
        });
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
  const dialog = checked && (
    <ProposedTask
      key={checked.times}
      proposed={{
        title: titleOf(checked.proposal),
        due_at: checked.proposal.at ?? undefined,
        assignee_id: checked.proposal.assignee?.id,
        customer: checked.proposal.customer,
      }}
      onClose={() => {
        setChecked(undefined);
      }}
    />
  );
  return { doing, dialog };
}
