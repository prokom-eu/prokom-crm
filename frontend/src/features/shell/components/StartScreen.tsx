"use client";

import { Sparkles } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { ScreenTiles } from "@/features/menu/components/ScreenTiles";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { homeOf, moduleScreens, START } from "@/features/menu/lib/screens";
import { Button } from "@/shared/ui/Button";
import { Skeleton } from "@/shared/ui/Skeleton";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";
import { MenuFailed } from "./MenuFailed";
import { ScreenHeading } from "./ScreenHeading";

/** Kto ma ekran „Dziś”, idzie prosto do niego. Pozostałych start prowadzi do ich ekranów. */
export function StartScreen() {
  const { data: me } = useMe();
  const { data: menu, isPending } = useMenu();
  const router = useRouter();
  const home = homeOf(menu).path;
  useEffect(() => {
    if (home !== START.path) router.replace(home);
  }, [router, home]);
  const screens = moduleScreens(menu).filter(({ path }) => path !== START.path);
  // why: bez czekania kto ma ekran „Dziś”, zobaczyłby na chwilę powitanie, a potem przeskok.
  const isDeciding = isPending || home !== START.path;
  return (
    <main className="flex flex-col gap-5 px-4 py-5 tablet:px-5">
      {isDeciding ? (
        <Skeleton label={texts.menu.loading} lines={4} />
      ) : (
        <ScreenHeading
          title={texts.start.title(me?.full_name.split(" ")[0])}
          lead={screens.length > 0 ? texts.start.lead : undefined}
        />
      )}
      <MenuFailed />
      {!isDeciding && screens.length > 0 && <ScreenTiles screens={screens} />}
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
