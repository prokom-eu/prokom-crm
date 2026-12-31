"use client";

import { useRef } from "react";

import { useMenu } from "@/features/menu/hooks/useMenu";

import { useMenuWindow } from "../hooks/useMenuWindow";
import { texts } from "../texts";
import { AreaRail } from "./AreaRail";
import { homeOf } from "@/features/menu/lib/screens";
import { MenuPanel } from "./MenuPanel";
import { WidthHandle } from "./WidthHandle";

/** Menu na pełną wysokość okna. Na telefonie zastępuje je pasek na dole. */
export function Menu({ personName }: { personName: string | undefined }) {
  const element = useRef<HTMLElement>(null);
  const { data: menu, isError } = useMenu();
  const { pathname, area, isPeeking, choose, toggle, leave } = useMenuWindow(menu, element);
  const state = menu ? "ready" : isError ? "failed" : "loading";
  return (
    <nav
      ref={element}
      aria-label={texts.menu.title}
      data-peeking={isPeeking ? true : undefined}
      className="surface-rail group fixed inset-y-0 left-0 z-20 hidden w-22.5 rounded-r-card data-peeking:w-(--menu-width) tablet:flex desktop:menu-open:w-(--menu-width)"
    >
      <AreaRail
        areas={menu?.areas ?? []}
        current={area?.code}
        onChoose={choose}
        onExpand={toggle}
        personName={personName}
      />
      <MenuPanel
        area={area}
        home={homeOf(menu)}
        pathname={pathname}
        state={state}
        onToggle={toggle}
        onLeave={leave}
      />
      <WidthHandle />
    </nav>
  );
}
