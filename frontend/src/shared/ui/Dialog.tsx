"use client";

import { X } from "lucide-react";
import { Dialog as Radix } from "radix-ui";
import { type ReactNode, useRef } from "react";

import { Button } from "./Button";

interface Props {
  title: string;
  text?: string;
  /** Przycisk, który otwiera okno. Bez niego oknem steruje `open`. */
  trigger?: ReactNode;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  children: ReactNode;
}

export function Dialog({ title, text, trigger, children, ...state }: Props) {
  const opener = useRef<Element | null>(null);
  return (
    <Radix.Root {...state}>
      {trigger && <Radix.Trigger asChild>{trigger}</Radix.Trigger>}
      <Radix.Portal>
        <Radix.Overlay className="fixed inset-0 z-40 bg-scrim" />
        <Radix.Content
          onOpenAutoFocus={() => {
            opener.current = document.activeElement;
          }}
          // why: Radix oddaje fokus tylko własnemu przyciskowi, a okno otwiera też lista i skrót.
          onCloseAutoFocus={(event) => {
            const element = opener.current;
            if (!(element instanceof HTMLElement) || element === document.body) return;
            if (!element.isConnected) return;
            event.preventDefault();
            element.focus();
          }}
          {...(text ? {} : { "aria-describedby": undefined })}
          className="surface-window appear fixed inset-x-3 top-1/2 z-50 mx-auto flex max-h-[calc(100dvh-2rem)] max-w-120 -translate-y-1/2 flex-col gap-5 overflow-y-auto rounded-card p-6 text-ink wrap-anywhere"
        >
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <Radix.Title className="text-title leading-tight font-bold tracking-tight">
                {title}
              </Radix.Title>
              {text && (
                <Radix.Description className="mt-1.5 text-ink-muted">{text}</Radix.Description>
              )}
            </div>
            <Radix.Close asChild>
              <Button tone="neutral" size="icon" aria-label="Zamknij">
                <X aria-hidden className="size-5" />
              </Button>
            </Radix.Close>
          </div>
          {children}
        </Radix.Content>
      </Radix.Portal>
    </Radix.Root>
  );
}
