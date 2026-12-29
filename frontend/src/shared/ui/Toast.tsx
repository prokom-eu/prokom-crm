"use client";

import { Toast as Radix } from "radix-ui";
import { createContext, type ReactNode, useCallback, useContext, useMemo, useState } from "react";

import { Button } from "./Button";

const VISIBLE_FOR = 6000;

interface Message {
  id: number;
  text: string;
  undo?: (() => void) | undefined;
}

interface ToastApi {
  /** „Oferta wysłana”. `undo` tylko dla czynności, którą naprawdę da się cofnąć. */
  show: (text: string, options?: { undo?: () => void }) => void;
}

const ToastContext = createContext<ToastApi | null>(null);

export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (!api) throw new Error("useToast needs ToastProvider above it");
  return api;
}

export function ToastProvider({ children }: { children: ReactNode }) {
  // why: jedno naraz, żeby „Cofnij” zawsze dotyczyło ostatniej czynności.
  const [message, setMessage] = useState<Message | null>(null);
  const show = useCallback<ToastApi["show"]>((text, options) => {
    setMessage((last) => ({ id: (last?.id ?? 0) + 1, text, undo: options?.undo }));
  }, []);
  const api = useMemo(() => ({ show }), [show]);

  return (
    <ToastContext value={api}>
      <Radix.Provider label="Powiadomienie" duration={VISIBLE_FOR}>
        {children}
        {message && (
          <Radix.Root
            key={message.id}
            onOpenChange={(open) => {
              if (!open) setMessage(null);
            }}
            className="surface-hero appear flex items-center gap-4 rounded-row py-2.5 pr-2.5 pl-5"
          >
            <Radix.Description className="min-w-0 flex-1 font-name wrap-anywhere">
              {message.text}
            </Radix.Description>
            {message.undo && (
              <Radix.Action asChild altText="Cofnij ostatnią czynność" onClick={message.undo}>
                <Button tone="onColorQuiet">Cofnij</Button>
              </Radix.Action>
            )}
          </Radix.Root>
        )}
        <Radix.Viewport
          label="Powiadomienia ({hotkey})"
          className="fixed inset-x-3 bottom-[calc(6.5rem+env(safe-area-inset-bottom))] z-50 mx-auto max-w-120 tablet:bottom-6"
        />
      </Radix.Provider>
    </ToastContext>
  );
}
