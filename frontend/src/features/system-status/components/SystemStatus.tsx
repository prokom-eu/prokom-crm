"use client";

import { Button } from "@/shared/ui/Button";

import { useSystemStatus } from "../hooks/useSystemStatus";
import { texts } from "../texts";

export function SystemStatus() {
  const { isSuccess, isFetching, refetch } = useSystemStatus();

  if (isFetching) return <p role="status">{texts.checking}</p>;
  if (isSuccess) return <p role="status">{texts.working}</p>;
  return (
    <div className="flex flex-col items-start gap-4">
      <p role="alert">{texts.unavailable}</p>
      <Button
        tone="neutral"
        onClick={() => {
          void refetch();
        }}
      >
        {texts.retry}
      </Button>
    </div>
  );
}
