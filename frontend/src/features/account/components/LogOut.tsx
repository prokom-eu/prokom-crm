"use client";

import { useMutation } from "@tanstack/react-query";
import { LogOut as Icon } from "lucide-react";

import { logOut } from "@/features/auth/api";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { LOGIN } from "@/features/auth/lib/addresses";
import { leaveTo } from "@/shared/navigation";
import { Button } from "@/shared/ui/Button";

import { texts } from "../texts";

export function LogOut() {
  const { mutate, isPending, error } = useMutation({
    mutationFn: logOut,
    onSuccess: () => {
      leaveTo(LOGIN);
    },
  });
  return (
    <div className="flex flex-col items-start gap-3">
      <Button
        tone="neutral"
        busy={isPending}
        onClick={() => {
          mutate();
        }}
      >
        <Icon aria-hidden className="size-5" />
        {texts.logOut}
      </Button>
      <ErrorNote error={error} />
    </div>
  );
}
