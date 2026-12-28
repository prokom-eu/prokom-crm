"use client";

import { cva, type VariantProps } from "class-variance-authority";
import { LoaderCircle } from "lucide-react";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";

const button = cva(
  "press inline-flex items-center justify-center gap-2.5 rounded-pill text-center font-bold select-none disabled:cursor-not-allowed disabled:opacity-60 aria-busy:cursor-progress",
  {
    variants: {
      tone: {
        primary: "bg-primary text-on-primary",
        neutral: "bg-neutral text-ink",
        /** Na karcie głównej: najważniejszy ruch. */
        onColor: "bg-on-primary text-primary-deep",
        /** Na karcie głównej: pozostałe. */
        onColorQuiet: "bg-on-color-sunken text-on-primary",
      },
      size: {
        regular: "min-h-11.5 px-5 py-2 text-label",
        large: "min-h-14 px-7 py-2.5 text-lead",
        icon: "size-11.5 shrink-0",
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
