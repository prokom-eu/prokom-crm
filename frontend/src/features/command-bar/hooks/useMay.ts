import { useMe } from "@/features/account/hooks/useMe";
import { useMenu } from "@/features/menu/hooks/useMenu";
import { moduleScreens } from "@/features/menu/lib/screens";

/** Czy osoba ma prawo i ekran. Ekranu wyłączonego klocka nie ma w menu, a prawo do niego zostaje. */
export function useMay() {
  const { data: me } = useMe();
  const { data: menu } = useMenu();
  return (right: string, path: string) =>
    (me?.permissions.includes(right) ?? false) &&
    moduleScreens(menu).some((screen) => screen.path === path);
}
