"use client";

import { UserRound } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { ScreenTiles } from "@/features/menu/components/ScreenTiles";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { screensOf, START } from "@/features/menu/lib/screens";
import { Card } from "@/shared/ui/Card";
import { ListItem } from "@/shared/ui/ListItem";

import { texts } from "../texts";
import { MenuFailed } from "./MenuFailed";
import { ScreenHeading } from "./ScreenHeading";

/** Na telefonie: wszystkie ekrany osoby w jednym miejscu. */
export function MoreScreen() {
  const { data: menu } = useMenu();
  const { data: me } = useMe();
  return (
    <main className="flex flex-col gap-4 px-4 py-5 tablet:px-5">
      <ScreenHeading title={texts.more.title} lead={texts.more.lead} />
      <MenuFailed />
      <ScreenTiles screens={screensOf(menu).filter(({ path }) => path !== START.path)} />
      {me && (
        <Card aria-label={texts.account} className="py-2">
          <ul>
            <ListItem icon={UserRound} title={me.full_name} detail={me.email} />
          </ul>
        </Card>
      )}
    </main>
  );
}
