"use client";

import { CloudOff } from "lucide-react";

import { useCapture } from "@/features/capture/components/CaptureProvider";

import { useIsOnline } from "../hooks/useIsOnline";
import { texts } from "../texts";

export function OfflineNote() {
  const { canCapture } = useCapture();
  if (useIsOnline()) return null;
  return (
    <p
      role="alert"
      className="mx-4 mb-3 flex items-start gap-2.5 rounded-row bg-warn-bg px-4.5 py-3 font-name text-warn-text tablet:mx-5"
    >
      <CloudOff aria-hidden className="mt-0.5 size-5 shrink-0" />
      {canCapture ? texts.offlineWithCapture : texts.offline}
    </p>
  );
}
