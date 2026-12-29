import { Phone, Sparkles } from "lucide-react";

import { Button } from "@/shared/ui/Button";
import { Logo } from "@/shared/ui/Logo";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";

/** Pusta strona wejściowa. Logowanie i ekrany klientów: fala 3 (docs/18-strefy.md). */
export function PortalStart() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-150 flex-col gap-8 px-4 py-8">
      <Logo />
      <h1 className="text-screen leading-none font-bold">{texts.title}</h1>
      <StateMessage
        icon={Sparkles}
        title={texts.heading}
        text={texts.text}
        actions={
          <Button asChild>
            <a href={texts.phone}>
              <Phone aria-hidden className="size-5" />
              {texts.call}
            </a>
          </Button>
        }
      />
    </main>
  );
}
