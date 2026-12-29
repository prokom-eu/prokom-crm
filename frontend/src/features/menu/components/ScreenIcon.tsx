import {
  AppWindow,
  Banknote,
  Building2,
  House,
  type LucideIcon,
  Palette,
  Store,
  TrendingUp,
  UserRound,
  UsersRound,
  Wrench,
} from "lucide-react";

import type { AreaCode, Screen } from "../lib/screens";

const AREAS: Record<AreaCode, LucideIcon> = {
  today: House,
  sales: TrendingUp,
  shop: Store,
  delivery: Wrench,
  money: Banknote,
  team: UsersRound,
  company: Building2,
};
const OWN: Record<string, LucideIcon> = { "/": House, "/konto": UserRound, "/wyglad": Palette };

interface Props {
  className?: string;
}

export function AreaIcon({ code, className }: Props & { code: AreaCode }) {
  const Icon = AREAS[code];
  return <Icon aria-hidden className={className} strokeWidth={1.9} />;
}

export function ScreenIcon({ screen, className }: Props & { screen: Screen }) {
  if (screen.area)
    return <AreaIcon code={screen.area.code} {...(className ? { className } : {})} />;
  const Icon = OWN[screen.path] ?? AppWindow;
  return <Icon aria-hidden className={className} strokeWidth={1.9} />;
}
