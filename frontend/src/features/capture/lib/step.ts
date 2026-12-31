import { ApiProblem } from "@/shared/api/problem";

import type { Attachment, Waiting } from "./waiting";

/** Jedno zapytanie do serwera: tekst zapisu albo jedno zdjęcie. */
export interface Step {
  one: Waiting;
  photo?: Attachment;
}

const MAY_PASS = { statuses: [401, 408, 429], codes: ["csrf_failed", "draft_of_other_person"] };

/** Odmowa nie zmieni się od powtarzania. Brak sieci, awaria i koniec sesji mogą. */
export const isRefusal = (error: unknown): error is ApiProblem =>
  error instanceof ApiProblem &&
  error.status < 500 &&
  !MAY_PASS.statuses.includes(error.status) &&
  !MAY_PASS.codes.includes(error.code);

export const isLoggedOut = (error: unknown) => error instanceof ApiProblem && error.status === 401;

/** Serwer ma już wszystko. */
export const isSent = ({ draftId, photos }: Waiting) => !!draftId && photos.length === 0;

/** Najpierw teksty, bo zdjęcie przy słabym zasięgu idzie minutami, a klient może czekać dziś. */
export function nextStep(waiting: Waiting[], tried: Set<string>): Step | undefined {
  const note = waiting.find(({ key, draftId, refusal }) => !draftId && !refusal && !tried.has(key));
  if (note) return { one: note };
  for (const one of waiting) {
    const photo = one.photos.find(({ key, refusal }) => !refusal && !tried.has(key));
    if (one.draftId && photo) return { one, photo };
  }
  return undefined;
}

/** Odmowa zostaje przy tym, czego dotyczy: złe zdjęcie nie zatrzymuje dobrych. */
export const refusing =
  ({ photo }: Step, refusal: string) =>
  (kept: Waiting): Waiting =>
    photo
      ? {
          ...kept,
          photos: kept.photos.map((other) =>
            other.key === photo.key ? { ...other, refusal } : other,
          ),
        }
      : { ...kept, refusal };
