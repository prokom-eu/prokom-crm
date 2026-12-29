"use client";

import { TriangleAlert } from "lucide-react";

import { Button } from "@/shared/ui/Button";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";

/** Awaria jednego ekranu. Menu i pasek działają dalej. */
export function BrokenScreen({ onRetry }: { onRetry: () => void }) {
  return (
    <main className="mx-auto max-w-150 px-4 py-5">
      <StateMessage
        icon={TriangleAlert}
        title={texts.broken.title}
        text={texts.broken.text}
        actions={<Button onClick={onRetry}>{texts.broken.retry}</Button>}
      />
    </main>
  );
}
