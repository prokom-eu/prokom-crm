import { CloudUpload } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { loginAddress } from "@/features/auth/lib/addresses";
import { useIsOnline } from "@/features/shell/hooks/useIsOnline";

import { DRAFTS_PATH } from "../lib/capture";
import { refusalOf } from "../lib/waiting";
import { texts } from "../texts";
import { useCapture } from "./CaptureProvider";

const { waiting: words } = texts;
const LINK = "inline-flex min-h-11 items-center underline";

/** Mówi na każdym ekranie, że coś jeszcze nie doszło. O zwykłym wysyłaniu milczy. */
export function WaitingNote() {
  const { waiting, late, needsLogin, lasts } = useCapture();
  const isOnline = useIsOnline();
  const pathname = usePathname();
  const refused = waiting.filter(refusalOf).length;
  const coming = waiting.filter((one) => !refusalOf(one) && (!lasts || late.has(one.key))).length;
  if (!refused && !coming) return null;
  return (
    <p
      role="status"
      className="mx-4 mb-3 flex items-center gap-x-2.5 rounded-row bg-warn-bg px-4.5 py-1 font-name text-warn-text tablet:mx-5"
    >
      <CloudUpload aria-hidden className="size-5 shrink-0" />
      <span className="min-w-0 flex-1 py-2">
        {refused ? words.refused(refused) : words.count(coming)}
        {coming > 0 && needsLogin && `. ${words.login}`}
        {!lasts && `. ${words.keepOpen}`}
      </span>
      {/* why: bez sieci przeglądarka zamiast listy pokazałaby swój błąd i zabrała panel. */}
      {isOnline &&
        (needsLogin ? (
          <a href={loginAddress(pathname, { sessionEnded: true })} className={LINK}>
            {words.toLogin}
          </a>
        ) : (
          <Link href={DRAFTS_PATH} className={LINK}>
            {words.see}
          </Link>
        ))}
    </p>
  );
}
