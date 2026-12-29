"use client";

import { BrokenScreen } from "@/features/shell/components/BrokenScreen";

export default function PanelError({ reset }: { reset: () => void }) {
  return <BrokenScreen onRetry={reset} />;
}
