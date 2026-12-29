import { Lock } from "lucide-react";
import Link from "next/link";

import { Button } from "@/shared/ui/Button";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";

/** Zły adres i brak prawa wyglądają tak samo: ekran nie zdradza, że coś istnieje. */
export function MissingScreen() {
  return (
    <main className="mx-auto max-w-150 px-4 py-5">
      <StateMessage
        icon={Lock}
        title={texts.missing.title}
        text={texts.missing.text}
        actions={
          <Button asChild>
            <Link href="/">{texts.missing.back}</Link>
          </Button>
        }
      />
    </main>
  );
}
