import {
  AppWindow,
  Banknote,
  Building2,
  FolderOpen,
  House,
  ListChecks,
  type LucideIcon,
  NotebookPen,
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
/** Ekrany z dolnego paska telefonu: tam sam znak obszaru powtarzałby się obok siebie. */
const SCREENS: Record<string, LucideIcon> = {
  "/": House,
  "/dzis": House,
  "/konto": UserRound,
  "/wyglad": Palette,
  "/sprawy": FolderOpen,
  "/zadania": ListChecks,
  "/szybko": NotebookPen,
  "/klienci": UsersRound,
};

interface Props {
  className?: string;
}

export function AreaIcon({ code, className }: Props & { code: AreaCode }) {
  const Icon = AREAS[code];
  return <Icon aria-hidden className={className} strokeWidth={1.9} />;
}

export function ScreenIcon({ screen, className }: Props & { screen: Screen }) {
  const Icon = SCREENS[screen.path];
  if (!Icon && screen.area)
    return <AreaIcon code={screen.area.code} {...(className ? { className } : {})} />;
  const Shown = Icon ?? AppWindow;
  return <Shown aria-hidden className={className} strokeWidth={1.9} />;
}
