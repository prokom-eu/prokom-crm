import { CloudUpload } from "lucide-react";
import Link from "next/link";

import { DRAFTS_PATH } from "../lib/capture";
import { texts } from "../texts";
import { useCapture } from "./CaptureProvider";

const { waiting: words } = texts;

/** Mówi na każdym ekranie, że coś jeszcze nie doszło. W trakcie zwykłego wysyłania milczy. */
export function WaitingNote() {
  const { waiting, isSending } = useCapture();
  const refused = waiting.filter(({ refusal }) => refusal).length;
  const coming = waiting.length - refused;
  if (!refused && (isSending || !coming)) return null;
  return (
    <p
      role="status"
      className="mx-4 mb-3 flex items-center gap-x-2.5 rounded-row bg-warn-bg px-4.5 py-1 font-name text-warn-text tablet:mx-5"
    >
      <CloudUpload aria-hidden className="size-5 shrink-0" />
      <span className="min-w-0 flex-1 py-2">
        {refused ? words.refused(refused) : words.count(coming)}
      </span>
      <Link href={DRAFTS_PATH} className="inline-flex min-h-11 items-center underline">
        {words.see}
      </Link>
    </p>
  );
}
