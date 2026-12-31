"use client";

import { useMutation } from "@tanstack/react-query";
import { LogOut as Icon } from "lucide-react";

import { logOut } from "@/features/auth/api";
import { ErrorNote } from "@/features/auth/components/ErrorNote";
import { LOGIN } from "@/features/auth/lib/addresses";
import { useWaiting } from "@/features/capture/components/CaptureProvider";
import { texts as capture } from "@/features/capture/texts";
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
  const waiting = useWaiting();
  return (
    <div className="flex flex-col items-start gap-3">
      {waiting.length > 0 && (
        <p role="note" className="rounded-row bg-warn-bg px-4.5 py-3 text-warn-text">
          {capture.waiting.stays(waiting.length)}
        </p>
      )}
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
