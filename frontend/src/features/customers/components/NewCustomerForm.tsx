import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { type SubmitEvent, useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { adviceFromServer } from "@/features/forms/lib/advice";
import { type Read, readerOf, readMany } from "@/features/forms/lib/read";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { useToast } from "@/shared/ui/Toast";
import { useRequestKey } from "@/shared/useRequestKey";

import { addCustomer, type CardData, type Owner } from "../api";
import { customerAddress } from "../lib/customers";
import { texts } from "../texts";
import { CustomerPreview } from "./CustomerPreview";
import { CareStep, PersonStep, WhoStep } from "./NewCustomerSteps";

const { add } = texts;

const readNew = (read: Read) => {
  const person = {
    first_name: read("first_name"),
    last_name: read("last_name"),
    phone: read("phone"),
    email: read("email"),
  };
  return {
    card: {
      kind: read("kind") as CardData["kind"],
      name: read("name"),
      nip: read("nip"),
      lines: readMany<CardData["lines"][number]>(read, "lines"),
      source: read("source") as NonNullable<CardData["source"]>,
    },
    owner_id: read("owner_id"),
    person: Object.values(person).some(Boolean) ? person : null,
  };
};

export function NewCustomerForm({ owners, me }: { owners: Owner[]; me: string }) {
  const router = useRouter();
  const client = useQueryClient();
  const toast = useToast();
  const { keyOf } = useRequestKey();
  const [typed, setTyped] = useState<Read>(() => () => "");
  const { mutate, isPending, error } = useMutation({
    mutationFn: (read: Read & { content: string }) =>
      addCustomer(readNew(read), keyOf(read.content)),
    onSuccess: async ({ id }) => {
      await client.invalidateQueries({ queryKey: queryKeys.customers });
      toast.show(add.done);
      router.push(customerAddress(id));
    },
  });
  const mistakes = error instanceof ApiProblem ? error.errors : {};
  const mistake = (name: string) => mistakes[name]?.join(" ");
  return (
    <form
      // why: dane klientów nie mają zostać w podpowiedziach wspólnego komputera.
      autoComplete="off"
      onSubmit={(event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();
        mutate(readerOf(event.currentTarget));
      }}
      onInput={(event) => {
        const form = event.currentTarget;
        // why: pola wyboru zapisują wartość dopiero po odświeżeniu ekranu.
        requestAnimationFrame(() => {
          setTyped(() => readerOf(form));
        });
      }}
      className="grid items-start gap-4.5 desktop:grid-cols-[2fr_1fr]"
    >
      <div className="flex min-w-0 flex-col gap-4.5">
        <WhoStep mistake={mistake} />
        <PersonStep mistake={mistake} />
        <CareStep owners={owners} me={me} mistake={mistake} />
      </div>
      <div className="flex min-w-0 flex-col gap-4.5">
        <CustomerPreview read={typed} />
        <ErrorNote error={error} advice={adviceFromServer} />
        <Button type="submit" size="large" wide busy={isPending}>
          {add.submit}
        </Button>
        <p className="text-center text-small text-ink-muted">{add.after}</p>
      </div>
    </form>
  );
}
