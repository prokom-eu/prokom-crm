"use client";

import { type KeyboardEvent, type PointerEvent, useRef, useState } from "react";

import { useChangePreferences, usePreferences } from "@/features/appearance/hooks/usePreferences";
import { USUAL_LOOK } from "@/features/appearance/lib/preferences";

import { texts } from "../texts";

const NARROWEST = 280;
const WIDEST = 520;
const STEP = 10;
const within = (width: number) => Math.min(WIDEST, Math.max(NARROWEST, Math.round(width)));

/** Uchwyt na krawędzi menu. Szerokość widać od razu, a zapis idzie raz, na koniec ruchu. */
export function WidthHandle() {
  const { menu_width: saved } = usePreferences();
  const change = useChangePreferences();
  const [moved, setMoved] = useState<number | null>(null);
  // why: puszczenie myszy bywa szybsze niż odmalowanie po ostatnim ruchu.
  const latest = useRef<number | null>(null);
  const width = moved ?? saved;

  const show = (next: number) => {
    latest.current = within(next);
    setMoved(within(next));
    document.documentElement.style.setProperty("--menu-width", `${String(within(next))}px`);
  };
  const keep = () => {
    const chosen = latest.current;
    if (chosen === null) return;
    latest.current = null;
    if (chosen !== saved) change({ menu_width: chosen });
    setMoved(null);
  };
  const onKeyDown = (event: KeyboardEvent) => {
    const keys: Record<string, number> = {
      ArrowLeft: width - STEP,
      ArrowRight: width + STEP,
      Home: NARROWEST,
      End: WIDEST,
    };
    const next = keys[event.key];
    if (next === undefined) return;
    event.preventDefault();
    show(next);
  };
  const onPointerMove = (event: PointerEvent) => {
    // Menu zaczyna się przy lewej krawędzi okna, więc miejsce kursora to szerokość.
    if (event.currentTarget.hasPointerCapture(event.pointerId)) show(event.clientX);
  };

  return (
    /* eslint-disable jsx-a11y/no-noninteractive-element-interactions, jsx-a11y/no-noninteractive-tabindex -- why: ruchomy `separator` jest elementem sterującym (ARIA, window splitter), a reguła zna tylko nieruchomy. */
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label={texts.menu.width}
      aria-valuenow={width}
      aria-valuemin={NARROWEST}
      aria-valuemax={WIDEST}
      title={texts.menu.widthHint}
      tabIndex={0}
      onKeyDown={onKeyDown}
      onKeyUp={keep}
      onBlur={keep}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
      }}
      onPointerMove={onPointerMove}
      onPointerUp={keep}
      onPointerCancel={keep}
      onDoubleClick={() => {
        change({ menu_width: USUAL_LOOK.menu_width });
      }}
      className="group absolute top-1/2 -right-3 hidden h-24 w-6 -translate-y-1/2 cursor-col-resize touch-none items-center justify-center rounded-pill desktop:menu-open:flex"
    >
      <span className="h-15 w-1.5 rounded-pill border border-field-line bg-panel transition-[height] group-hover:h-20" />
    </div>
    /* eslint-enable jsx-a11y/no-noninteractive-element-interactions, jsx-a11y/no-noninteractive-tabindex */
  );
}
