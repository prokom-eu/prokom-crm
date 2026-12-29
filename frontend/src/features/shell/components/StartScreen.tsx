"use client";

import { Sparkles } from "lucide-react";
import Link from "next/link";

import { useMe } from "@/features/account/hooks/useMe";
import { ScreenTiles } from "@/features/menu/components/ScreenTiles";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { moduleScreens, START } from "@/features/menu/lib/screens";
import { Button } from "@/shared/ui/Button";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";
import { MenuFailed } from "./MenuFailed";
import { ScreenHeading } from "./ScreenHeading";

/** Ekran „Dziś” zastąpi go w kroku 1.9. Do tego czasu prowadzi do tego, co osoba już ma. */
export function StartScreen() {
  const { data: me } = useMe();
  const { data: menu } = useMenu();
  const screens = moduleScreens(menu).filter(({ path }) => path !== START.path);
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      <ScreenHeading
        title={texts.start.title(me?.full_name.split(" ")[0])}
        lead={screens.length > 0 ? texts.start.lead : undefined}
      />
      <MenuFailed />
      {screens.length > 0 && <ScreenTiles screens={screens} />}
      {menu && screens.length === 0 && (
        <StateMessage
          icon={Sparkles}
          title={texts.start.emptyTitle}
          text={texts.start.emptyText}
          actions={
            <>
              <Button asChild>
                <Link href="/wyglad">{texts.appearance}</Link>
              </Button>
              <Button asChild tone="neutral">
                <Link href="/konto">{texts.account}</Link>
              </Button>
            </>
          }
        />
      )}
    </main>
  );
}
