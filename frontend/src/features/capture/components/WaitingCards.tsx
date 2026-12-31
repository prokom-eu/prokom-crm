import { useState } from "react";

import { formatWhen } from "@/shared/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { Dialog } from "@/shared/ui/Dialog";

import { refusalOf, type Waiting } from "../lib/waiting";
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
  const { retry, needsLogin } = useCapture();
  const { note, photos, draftId } = one;
  const refusal = refusalOf(one);
  const said = [note.text, note.phone].filter(Boolean).join("\n");
  return (
    <li className="flex flex-col gap-1 border-b border-hairline py-3 last:border-0">
      <p className="font-name whitespace-pre-line">{said || words.empty}</p>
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
            <Remove one={one} />
          </div>
        </>
      ) : (
        <p className="text-small text-ink-muted">{needsLogin ? words.textLogin : words.text}</p>
      )}
    </li>
  );
}

/** Jedyny sposób, żeby zapis zniknął bez wysłania, więc pyta. */
function Remove({ one }: { one: Waiting }) {
  const { remove } = useCapture();
  const [isOpen, setIsOpen] = useState(false);
  return (
    <Dialog
      open={isOpen}
      onOpenChange={setIsOpen}
      title={words.remove.title}
      text={one.draftId ? words.remove.photosOnly : words.remove.text}
      trigger={
        <Button tone="quiet" size="inRow">
          {words.remove.open}
        </Button>
      }
    >
      <Button onClick={() => void remove(one.key)}>{words.remove.submit}</Button>
    </Dialog>
  );
}
