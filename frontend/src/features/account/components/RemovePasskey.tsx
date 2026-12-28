"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { queryKeys } from "@/shared/api/queryKeys";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";

import { removePasskey } from "../api";
import { useSensitiveAction } from "../hooks/useSensitiveAction";
import { texts } from "../texts";

export function RemovePasskey({ id, name }: { id: string; name: string }) {
  const client = useQueryClient();
  const [isOpen, setIsOpen] = useState(false);
  const { mutate, reset, isPending, error } = useSensitiveAction(removePasskey, () => {
    setIsOpen(false);
    return client.invalidateQueries({ queryKey: queryKeys.passkeys });
  });
  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        reset();
        setIsOpen(open);
      }}
      title={texts.passkeys.removeTitle}
      text={texts.passkeys.removeText(name)}
      trigger={
        <Button tone="quiet" aria-label={texts.passkeys.removeNamed(name)}>
          {texts.passkeys.remove}
        </Button>
      }
    >
      <ErrorNote error={error} />
      <Button
        busy={isPending}
        onClick={() => {
          mutate(id);
        }}
      >
        {texts.passkeys.remove}
      </Button>
    </Dialog>
  );
}
