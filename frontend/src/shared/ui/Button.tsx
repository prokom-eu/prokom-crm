"use client";

import { cva, type VariantProps } from "class-variance-authority";
import { LoaderCircle } from "lucide-react";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";

import { useKeepPlace } from "../keepPlace";

const button = cva(
  "press inline-flex items-center justify-center gap-2.5 text-center font-bold select-none disabled:cursor-not-allowed disabled:opacity-60 aria-busy:cursor-progress",
  {
    variants: {
      tone: {
        primary: "bg-primary text-on-primary",
        neutral: "bg-neutral text-ink",
        /** Sam napis: droga na skróty albo powrót. */
        quiet: "text-primary-text",
        /** Na karcie głównej: najważniejszy ruch. */
        onColor: "bg-on-primary text-primary-deep",
        /** Na karcie głównej: pozostałe. */
        onColorQuiet: "bg-on-color-sunken text-on-primary",
      },
      size: {
        regular: "rounded-pill min-h-11.5 px-5 py-2 text-label",
        large: "rounded-pill min-h-14 px-7 py-2.5 text-lead",
        icon: "rounded-pill size-11.5 shrink-0",
        /** Czynność w wierszu tabeli: sam napis, bez miejsca po bokach. */
        inRow: "min-h-11.5 min-w-11.5 py-2 text-label",
        /** Obok pola formularza, tej samej wysokości. */
        field: "size-13 shrink-0 rounded-field",
      },
      wide: { true: "w-full" },
    },
    defaultVariants: { tone: "primary", size: "regular" },
  },
);

type Props = ComponentProps<"button"> &
  VariantProps<typeof button> &
  (
    | {
        /** Czynność trwa: przycisk zostaje na miejscu i nie przyjmuje drugiego kliknięcia. */
        busy?: boolean;
        asChild?: false;
      }
    // Wygląd przycisku na elemencie podanym w środku, np. na linku.
    | { busy?: never; asChild: true }
  );

export function Button(props: Props) {
  const { tone, size, wide, busy, asChild, className, onClick, children, ...rest } = props;
  useKeepPlace();
  const Element = asChild ? Slot.Root : "button";
  return (
    <Element
      {...(asChild ? {} : { type: "button" as const })}
      {...rest}
      aria-busy={busy ? true : undefined}
      // why: bez `disabled`, bo wyłączony przycisk gubi fokus klawiatury.
      onClick={(event) => {
        if (busy) event.preventDefault();
        else onClick?.(event);
      }}
      className={button({ tone, size, wide, className })}
    >
      {busy ? (
        <>
          <LoaderCircle aria-hidden className="size-4.5 shrink-0 animate-spin" />
          {children}
        </>
      ) : (
        children
      )}
    </Element>
  );
}
