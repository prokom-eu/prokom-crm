import { Paperclip } from "lucide-react";

import type { Draft } from "../api";
import { texts } from "../texts";

/** Zdjęcia i pliki szkicu. Zostają obok, dopóki ktoś nie potwierdzi, co z nich wynika. */
export function DraftFiles({ files }: Pick<Draft, "files">) {
  if (files.length === 0) return null;
  return (
    <ul aria-label={texts.photos} className="flex flex-wrap gap-x-5">
      {files.map(({ id, name }) => (
        <li key={id} className="min-w-0">
          {/* Serwer zawsze oddaje plik do pobrania, nigdy jako stronę. */}
          <a
            href={`/api/v1/files/${id}`}
            download
            className="inline-flex min-h-11 items-center gap-2 text-primary-text underline"
          >
            <Paperclip aria-hidden className="size-4 shrink-0" />
            {name}
          </a>
        </li>
      ))}
    </ul>
  );
}
