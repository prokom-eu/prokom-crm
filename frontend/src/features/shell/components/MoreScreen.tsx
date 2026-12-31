"use client";

import { Smartphone, UserRound } from "lucide-react";

import { useMe } from "@/features/account/hooks/useMe";
import { ScreenTiles } from "@/features/menu/components/ScreenTiles";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { homeOf, screensOf } from "@/features/menu/lib/screens";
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
      <ScreenTiles screens={screensOf(menu).filter(({ path }) => path !== homeOf(menu).path)} />
      {me && (
        <Card aria-label={texts.account} className="py-2">
          <ul>
            <ListItem icon={UserRound} title={me.full_name} detail={me.email} />
          </ul>
        </Card>
      )}
      <HowToInstall />
    </main>
  );
}

/** Znika w panelu otwartym z ekranu telefonu. */
const HowToInstall = () => (
  <Card className="[@media(display-mode:standalone)]:hidden">
    <h2 className="text-heading font-bold">{texts.install.title}</h2>
    <p className="mt-1 text-ink-muted">{texts.install.text}</p>
    <ul>
      {[texts.install.iphone, texts.install.android].map(({ title, how }) => (
        <ListItem key={title} icon={Smartphone} title={title} detail={how} />
      ))}
    </ul>
  </Card>
);
