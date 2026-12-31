import { useRef, useState } from "react";

import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { TextArea } from "@/shared/ui/TextArea";
import { useToast } from "@/shared/ui/Toast";

import { texts } from "../texts";

const { message } = texts;

/** Tekst do poprawienia i skopiowania. Do klienta wysyła go człowiek, nie panel. */
export function ReadyMessage({ start }: { start: string }) {
  const toast = useToast();
  const field = useRef<HTMLTextAreaElement>(null);
  // Na telefonie najpierw jedna sprawa i jeden przycisk, a wiadomość na życzenie.
  const [isShown, setIsShown] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(field.current?.value ?? "");
      toast.show(message.copied);
    } catch {
      field.current?.select();
      toast.show(message.failed);
    }
  };
  return (
    <>
      {!isShown && (
        <Button
          tone="neutral"
          size="large"
          className="tablet:hidden"
          onClick={() => {
            setIsShown(true);
          }}
        >
          {message.show}
        </Button>
      )}
      <Card className={`flex flex-col gap-4 ${isShown ? "" : "max-tablet:hidden"}`}>
        <TextArea
          ref={field}
          label={message.label}
          hint={message.hint}
          defaultValue={start}
          rows={7}
        />
        <Button tone="neutral" onClick={() => void copy()}>
          {message.copy}
        </Button>
      </Card>
    </>
  );
}
