"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";

import { PreferencesOnPage } from "@/features/appearance/components/PreferencesOnPage";
import { type Preferences, USUAL_LOOK } from "@/features/appearance/lib/preferences";
import { queryKeys } from "@/shared/api/queryKeys";
import { ToastProvider } from "@/shared/ui/Toast";

import { createQueryClient } from "./queryClient";

interface Props {
  /** Ustawienia osoby odczytane przez serwer strony; `null`, gdy nie zdążył ich poznać. */
  preferences?: Preferences | null;
  children: ReactNode;
}

export function Providers({ preferences = USUAL_LOOK, children }: Props) {
  // why: klient w stanie komponentu, żeby serwer nie dzielił pamięci danych między osobami.
  const [queryClient] = useState(() => {
    const client = createQueryClient();
    if (preferences) client.setQueryData(queryKeys.preferences, preferences);
    return client;
  });

  return (
    <QueryClientProvider client={queryClient}>
      <PreferencesOnPage />
      <ToastProvider>{children}</ToastProvider>
    </QueryClientProvider>
  );
}
