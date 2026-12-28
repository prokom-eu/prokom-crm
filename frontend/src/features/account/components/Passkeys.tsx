"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Fingerprint } from "lucide-react";
import { type SubmitEvent, useRef } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { adviceFor } from "@/features/auth/lib/advice";
import { PasskeyRefused, PasskeysUnsupported } from "@/features/auth/lib/passkeys";
import { ApiProblem } from "@/shared/api/problem";
import { queryKeys } from "@/shared/api/queryKeys";
import { formatDate } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Field } from "@/shared/ui/Field";
import { ListItem } from "@/shared/ui/ListItem";
import { Skeleton } from "@/shared/ui/Skeleton";

import { addPasskey, fetchPasskeys } from "../api";
import { useSensitiveAction } from "../hooks/useSensitiveAction";
import { texts } from "../texts";
import { RemovePasskey } from "./RemovePasskey";

export function Passkeys() {
  const saved = useQuery({ queryKey: queryKeys.passkeys, queryFn: fetchPasskeys });
  return (
    <Card aria-label={texts.passkeys.title} className="flex flex-col gap-4">
      <div>
        <h2 className="text-heading font-bold">{texts.passkeys.title}</h2>
        <p className="mt-1.5 text-ink-muted">{texts.passkeys.text}</p>
      </div>
      {saved.isPending && <Skeleton label={texts.passkeys.loading} />}
      <ErrorNote error={saved.error} />
      {saved.data?.length === 0 && <p>{texts.passkeys.none}</p>}
      {saved.data && saved.data.length > 0 && (
        <ul>
          {saved.data.map((passkey) => (
            <ListItem
              key={passkey.id}
              icon={Fingerprint}
              title={passkey.name}
              detail={`${texts.passkeys.added} ${formatDate(passkey.created_at)}`}
              aside={<RemovePasskey id={passkey.id} name={passkey.name} />}
            />
          ))}
        </ul>
      )}
      <NewPasskey />
    </Card>
  );
}

function NewPasskey() {
  const client = useQueryClient();
  const name = useRef<HTMLInputElement>(null);
  const { mutate, isPending, error } = useSensitiveAction(addPasskey, () => {
    if (name.current) name.current.value = "";
    return client.invalidateQueries({ queryKey: queryKeys.passkeys });
  });
  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    mutate(name.current?.value ?? "");
  };
  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <Field
        ref={name}
        label={texts.passkeys.name}
        hint={texts.passkeys.nameHint}
        maxLength={60}
        required
      />
      <ErrorNote error={error} advice={adviceForAdding} />
      <Button type="submit" busy={isPending}>
        {texts.passkeys.add}
      </Button>
    </form>
  );
}

function adviceForAdding(error: Error): string {
  if (error instanceof PasskeyRefused) return texts.passkeys.refused;
  if (error instanceof PasskeysUnsupported) return texts.passkeys.unsupported;
  const isOurRefusal = error instanceof ApiProblem && error.code === "invalid_passkey";
  return isOurRefusal ? texts.passkeys.notThisOne : adviceFor(error);
}
