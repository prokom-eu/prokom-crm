"use client";

import { usePathname } from "next/navigation";
import { type ReactNode, useState } from "react";

import { FeedbackDialog } from "@/features/feedback/components/FeedbackDialog";
import { useMe } from "@/features/account/hooks/useMe";
import { CaptureProvider } from "@/features/capture/components/CaptureProvider";
import { WaitingNote } from "@/features/capture/components/WaitingNote";
import { useMenu } from "@/features/menu/hooks/useMenu";

import { useInbox } from "@/features/notifications/hooks/useInbox";
import { useSamePerson } from "../hooks/useSamePerson";
import { texts } from "../texts";
import { Menu } from "./Menu";
import { OfflineNote } from "./OfflineNote";
import { PhoneNav } from "./PhoneNav";
import { TopBar } from "./TopBar";

const CONTENT = "tresc";

/** Rama każdego ekranu panelu (docs/17-wyglad.md §4). */
export function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const me = useSamePerson();
  const [isFeedbackOpen, setIsFeedbackOpen] = useState(false);
  return (
    <CaptureProvider>
      <a
        href={`#${CONTENT}`}
        className="fixed top-3 left-3 z-50 flex min-h-11.5 -translate-y-20 items-center rounded-pill bg-primary px-5 font-name text-on-primary focus:translate-y-0"
      >
        {texts.skip}
      </a>
      <Menu personName={me?.full_name} />
      <div className="flex min-h-dvh flex-col tablet:pl-22.5 desktop:menu-open:pl-(--menu-width)">
        <TopBar
          onFeedback={() => {
            setIsFeedbackOpen(true);
          }}
        />
        <OfflineNote />
        <WaitingNote />
        <div
          id={CONTENT}
          tabIndex={-1}
          className="flex-1 pb-[calc(6.5rem+env(safe-area-inset-bottom))] outline-none tablet:pb-8"
        >
          {children}
        </div>
      </div>
      <PhoneNav />
      <FeedbackDialog screen={pathname} open={isFeedbackOpen} onOpenChange={setIsFeedbackOpen} />
      <FreshSession key={pathname} />
    </CaptureProvider>
  );
}

/**
 * Pyta o menu i osobę przy każdym przejściu. Gdy w drugim oknie zalogował się ktoś inny, wychodzi
 * to na jaw, zanim ta osoba zobaczy cudze dane pod swoim nazwiskiem. Nowy moduł widać od razu, a serwer wie, że osoba pracuje:
 * samo przejście między ekranami nie woła API z przeglądarki, więc nie przedłużyłoby sesji.
 */
function FreshSession() {
  useMenu();
  useMe();
  useInbox();
  return null;
}
