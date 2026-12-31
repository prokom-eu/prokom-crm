import { ArrowDown, ArrowUp } from "lucide-react";
import type { ReactNode } from "react";

import { texts } from "../texts";

function Key({ children }: { children: ReactNode }) {
  return (
    <span className="flex h-7 min-w-7 items-center justify-center rounded-icon border border-hairline px-2 text-caption font-name text-ink">
      {children}
    </span>
  );
}

/** Przypomnienie klawiszy pod wynikami, tylko dla oka. */
export function Keys() {
  return (
    <p
      aria-hidden
      className="mt-1 hidden items-center gap-1.5 border-t border-hairline px-3 pt-3 pb-1 text-small text-ink-muted tablet:flex"
    >
      <Key>
        <ArrowUp className="size-3.5" />
      </Key>
      <Key>
        <ArrowDown className="size-3.5" />
      </Key>
      <span className="mr-3.5">{texts.keys.choose}</span>
      <Key>Enter</Key>
      <span className="mr-3.5">{texts.keys.run}</span>
      <Key>Esc</Key>
      <span>{texts.keys.close}</span>
    </p>
  );
}
