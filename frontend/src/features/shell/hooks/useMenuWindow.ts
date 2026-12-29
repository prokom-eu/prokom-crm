import { usePathname } from "next/navigation";
import { type RefObject, useEffect, useState } from "react";

import { useChangePreferences, usePreferences } from "@/features/appearance/hooks/usePreferences";
import { type AreaCode, areaAt, type Menu } from "@/features/menu/lib/screens";
import { useWindowKey } from "@/shared/useWindowKey";

// Od tej szerokości panel stron stoi obok treści; to samo co `--breakpoint-desktop` w tokens.css.
const WIDE = "(min-width: 1240px)";
const TYPING = "input, textarea, select, [contenteditable=true]";

interface Choice {
  area: AreaCode | undefined;
  /** Panel wysunięty nad treść, gdy menu jest zwinięte albo okno wąskie. */
  isPeeking: boolean;
  /** Na którym ekranie ktoś tak wybrał. Po przejściu menu znów pokazuje, gdzie jest osoba. */
  at: string;
}

const isTyping = (target: EventTarget | null) =>
  target instanceof Element && target.closest(TYPING) !== null;

/** Który obszar widać w menu i czy jego strony są rozwinięte (docs/17-wyglad.md §4). */
export function useMenuWindow(menu: Menu | undefined, element: RefObject<HTMLElement | null>) {
  const pathname = usePathname();
  const { menu_collapsed: isCollapsed } = usePreferences();
  const change = useChangePreferences();
  const [last, setLast] = useState<Choice>();
  const choice = last?.at === pathname ? last : undefined;
  const area =
    menu?.areas.find(({ code }) => code === choice?.area) ??
    areaAt(menu, pathname) ??
    menu?.areas[0];
  const isPeeking = choice?.isPeeking ?? false;

  const peek = (open: boolean, code = area?.code) => {
    setLast({ area: code, isPeeking: open, at: pathname });
  };
  // why: panel chowa się, gdy fokus jest poza menu, więc skrót klawiszowy musi go tam przenieść.
  const focusArea = (position = menu?.areas.findIndex(({ code }) => code === area?.code) ?? 0) => {
    const areas = element.current?.querySelectorAll<HTMLElement>("[aria-pressed]");
    (areas?.[position] ?? element.current?.querySelector("a"))?.focus();
  };
  const choose = (code: AreaCode) => {
    peek(!(isPeeking && code === area?.code), code);
  };
  const toggle = () => {
    if (!window.matchMedia(WIDE).matches) {
      peek(!isPeeking);
      return;
    }
    peek(false);
    change({ menu_collapsed: !isCollapsed });
  };

  useWindowKey((event) => {
    const { key, code, ctrlKey, metaKey, altKey, shiftKey } = event;
    if (key === "Escape" && isPeeking) {
      peek(false);
      // why: panel znika razem z tym, co miało fokus.
      if (element.current?.contains(document.activeElement)) focusArea();
    }
    if ((ctrlKey || metaKey) && !altKey && !shiftKey && key.toLowerCase() === "b") {
      // why: w polu z tekstem Ctrl B pogrubia.
      if (isTyping(event.target)) return;
      event.preventDefault();
      toggle();
      if (!window.matchMedia(WIDE).matches) focusArea();
    }
    // why: `code`, bo Alt zmienia znak. Prawy Alt na polskiej klawiaturze to Ctrl i Alt naraz.
    const digit = /^Digit([1-9])$/.exec(code)?.[1];
    const position = Number(digit) - 1;
    const wanted = altKey && !ctrlKey && !metaKey && menu?.areas[position];
    if (!wanted) return;
    event.preventDefault();
    peek(true, wanted.code);
    focusArea(position);
  });

  useEffect(() => {
    if (!isPeeking) return;
    const closeOutside = ({ target }: Event) => {
      if (target instanceof Node && element.current?.contains(target)) return;
      setLast(undefined);
    };
    document.addEventListener("pointerdown", closeOutside);
    // Wyjście klawiaturą, także skrótem do paska, którego panel by zasłaniał.
    document.addEventListener("focusin", closeOutside);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("focusin", closeOutside);
    };
  }, [isPeeking, element]);

  /** Wybrana strona mogła być już otwarta, więc adres się nie zmieni. */
  const leave = () => {
    setLast(undefined);
  };
  return { pathname, area, isPeeking, choose, toggle, leave };
}
