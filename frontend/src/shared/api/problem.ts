import type { components } from "./schema";

type Problem = components["schemas"]["Problem"];

/** Odmowa API: `code` dla programu, `message` dla człowieka (docs/03 §6). */
export class ApiProblem extends Error {
  readonly status: number;
  readonly code: string;
  readonly errors: Record<string, string[]>;
  readonly retryAfter: number | undefined;
  /** Czego brakuje, żeby przejść dalej. */
  readonly missing: NonNullable<Problem["missing"]>;
  /** Kto był pierwszy. */
  readonly owner: string | undefined;

  constructor(status: number, problem: Partial<Problem>) {
    super(problem.title ?? `Request failed with status ${String(status)}`);
    this.status = status;
    this.code = problem.code ?? "unknown";
    this.errors = problem.errors ?? {};
    this.retryAfter = problem.retry_after;
    this.missing = problem.missing ?? [];
    this.owner = problem.owner;
  }
}

/** Dane z odpowiedzi albo `ApiProblem`. Brak sieci zostaje zwykłym błędem `fetch`. */
export async function answerOf<Data>(
  call: Promise<{ data?: Data; error?: unknown; response: Response }>,
): Promise<Data> {
  const { data, error, response } = await call;
  if (response.ok) return data as Data;
  throw new ApiProblem(response.status, isObject(error) ? error : {});
}

function isObject(value: unknown): value is Partial<Problem> {
  return typeof value === "object" && value !== null;
}
