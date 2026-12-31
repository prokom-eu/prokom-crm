import { useState } from "react";

import { formatWhen } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Dialog } from "@/shared/ui/Dialog";

import type { Waiting } from "../lib/waiting";
import { texts } from "../texts";
import { useCapture } from "./CaptureProvider";

const { waiting: words } = texts;

/** To, co leży jeszcze na tym urządzeniu. Znika samo, gdy dojdzie do serwera. */
export function WaitingCards() {
  const { waiting } = useCapture();
  if (waiting.length === 0) return null;
  return (
    <Card>
      <h2 className="text-heading font-bold">{words.title}</h2>
      <ul aria-label={words.title}>
        {waiting.map((one) => (
          <WaitingItem key={one.key} one={one} />
        ))}
      </ul>
    </Card>
  );
}

function WaitingItem({ one }: { one: Waiting }) {
  const { retry } = useCapture();
  const { note, photos, refusal, draftId } = one;
  return (
    <li className="flex flex-col gap-1 border-b border-hairline py-3 last:border-0">
      <p className="font-name whitespace-pre-line">{note.text || note.phone || words.empty}</p>
      <p className="text-small text-ink-muted">
        {formatWhen(note.captured_at)}
        {photos.length > 0 && `, ${words.withPhotos(photos.length)}`}
      </p>
      {draftId && <p className="text-small text-ink-muted">{words.photosOnly}</p>}
      {refusal ? (
        <>
          <p className="text-danger-text">{refusal}</p>
          <div className="flex flex-wrap gap-x-5">
            <Button tone="quiet" size="inRow" onClick={() => void retry(one.key)}>
              {words.retry}
            </Button>
            <Remove id={one.key} />
          </div>
        </>
      ) : (
        <p className="text-small text-ink-muted">{words.text}</p>
      )}
    </li>
  );
}

/** Jedyny sposób, żeby zapis zniknął bez wysłania, więc pyta. */
function Remove({ id }: { id: string }) {
  const { remove } = useCapture();
  const [isOpen, setIsOpen] = useState(false);
  return (
    <Dialog
      open={isOpen}
      onOpenChange={setIsOpen}
      title={words.remove.title}
      text={words.remove.text}
      trigger={
        <Button tone="quiet" size="inRow">
          {words.remove.open}
        </Button>
      }
    >
      <Button onClick={() => void remove(id)}>{words.remove.submit}</Button>
    </Dialog>
  );
}
