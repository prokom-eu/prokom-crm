"use client";

import { CloudOff } from "lucide-react";

import { Button } from "@/shared/ui/Button";
import { StateMessage } from "@/shared/ui/StateMessage";

import { texts } from "../texts";

export function SystemUnavailable() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-150 flex-col justify-center p-5">
      <StateMessage
        icon={CloudOff}
        title={texts.unavailable.title}
        text={texts.unavailable.text}
        actions={
          <Button
            onClick={() => {
              window.location.reload();
            }}
          >
            {texts.unavailable.retry}
          </Button>
        }
      />
    </main>
  );
}
