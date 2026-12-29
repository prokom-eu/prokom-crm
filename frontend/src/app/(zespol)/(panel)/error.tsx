"use client";

import { BrokenScreen } from "@/features/shell/components/BrokenScreen";

// why: `reset` narysowałby ten sam błędny wynik, a `retry` pyta serwer jeszcze raz.
export default function PanelError({ retry }: { retry: () => void }) {
  return <BrokenScreen onRetry={retry} />;
}
