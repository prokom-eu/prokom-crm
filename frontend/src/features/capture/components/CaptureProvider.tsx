"use client";

import { createContext, type ReactNode, useCallback, useContext, useMemo, useState } from "react";

import { useMe } from "@/features/account/hooks/useMe";
import { useMenu } from "@/features/menu/hooks/useMenu";

import { useDraftQueue } from "../hooks/useDraftQueue";
import { canCapture, EMPTY, type Form, withText } from "../lib/capture";
import type { State } from "../lib/queue";
import { CaptureDialog } from "./CaptureDialog";

interface CaptureApi extends State {
  /** Bez prawa albo z wyłączonym klockiem nie ma ani przycisku, ani wejścia z paska. */
  canCapture: boolean;
  /** `text` to coś, co ktoś już wpisał, np. w pasku u góry. */
  open: (text?: string) => void;
  retry: (key: string) => Promise<void>;
  remove: (key: string) => Promise<void>;
}

const CaptureContext = createContext<CaptureApi | null>(null);

export function useCapture(): CaptureApi {
  const api = useContext(CaptureContext);
  if (!api) throw new Error("useCapture needs CaptureProvider above it");
  return api;
}

/** Moje niewysłane zapisy. Poza ramą panelu, gdzie nie ma Szybkiego zapisu, nic nie czeka. */
export const useWaiting = () => useContext(CaptureContext)?.waiting ?? [];

/**
 * Szybki zapis nad każdym ekranem. Jest oknem, a nie osobnym adresem, bo bez zasięgu przeglądarka
 * nie otworzy następnej strony.
 */
export function CaptureProvider({ children }: { children: ReactNode }) {
  const { data: menu } = useMenu();
  const { data: me } = useMe();
  const personId = canCapture(menu) ? me?.id : undefined;
  const { queue, state } = useDraftQueue(personId);
  const [isOpen, setIsOpen] = useState(false);
  // why: tu, a nie w oknie, bo dotknięcie obok zamyka okno, a tekst ma na nie poczekać.
  const [form, setForm] = useState<Form>(EMPTY);
  const open = useCallback((text = "") => {
    setForm((current) => withText(current, text));
    setIsOpen(true);
  }, []);
  const api = useMemo<CaptureApi>(
    () => ({
      ...state,
      canCapture: personId !== undefined,
      open,
      retry: async (key) => {
        await queue.retry(key);
        if (personId) await queue.send(personId, { isInBackground: false });
      },
      remove: queue.remove,
    }),
    [personId, open, state, queue],
  );
  return (
    <CaptureContext value={api}>
      {children}
      {personId && (
        <CaptureDialog
          queue={queue}
          personId={personId}
          form={form}
          onChange={setForm}
          open={isOpen}
          onOpenChange={setIsOpen}
        />
      )}
    </CaptureContext>
  );
}
