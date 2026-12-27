import { createHash } from "node:crypto";

const FIRST_PORT = 20_000;
const PORT_PAIRS = 10_000;

/** Porty wyliczone ze ścieżki worktree, żeby równoległe sesje sobie nie przeszkadzały (docs/11 §4). */
export function worktreePorts(directory: string) {
  const hash = createHash("sha256").update(directory).digest().readUInt32BE(0);
  const web = FIRST_PORT + (hash % PORT_PAIRS) * 2;
  return { web, api: web + 1 };
}
