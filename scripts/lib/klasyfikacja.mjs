// Decyduje, czy gałąź może scalić się sama, czy czeka na Krystiana (docs/15-praca-autonomiczna.md).
import { git } from "./repo.mjs";

export const WAIT = "czeka-na-krystiana";
export const OK = "zgoda-krystiana";
const CONFIG = "infra/github/stop-paths.json";
const MIGRATION = /\/migrations\/\d{4}_.*\.py$/;

export function classify({ root, base = "origin/main", head = "HEAD" }) {
  const run = (...args) => git(args, { cwd: root, stdio: ["ignore", "pipe", "pipe"] });
  const show = (ref, file) => run("show", `${ref}:${file}`);
  const cfg = JSON.parse(show(head, CONFIG));
  const changed = run("diff", "--no-renames", "--name-status", `${base}...${head}`).split("\n").filter(Boolean)
    .map((line) => { const [status, ...rest] = line.split("\t"); return { status, file: rest.join("\t") }; });
  const reasons = [], notes = [];
  for (const { status, file } of changed) {
    for (const rule of cfg.paths) {
      if (!globToRegExp(rule.pattern).test(file)) continue;
      // why: krok, który dopiero tworzy plik w chronionym miejscu, nie zmienia niczego, co już działa.
      if (rule.onlyExisting && status === "A") continue;
      reasons.push(`${file}: ${rule.reason}`);
    }
    if (MIGRATION.test(file) && status !== "D") {
      const body = show(head, file);
      const hit = cfg.migrationOperations.filter((op) => new RegExp(`\\bmigrations\\.${op}\\b`).test(body));
      // Do pierwszych prawdziwych danych (liveData: false) taka migracja niczego nie niszczy, więc tylko o niej informujemy.
      if (hit.length) (cfg.liveData ? reasons : notes).push(`${file}: migracja zmienia istniejące dane lub kolumny (${hit.join(", ")})`);
    }
    if (MIGRATION.test(file) && status !== "A") reasons.push(`${file}: zmiana migracji, która jest już na main`);
    for (const rule of cfg.appendOnly ?? []) {
      if (!globToRegExp(rule.pattern).test(file) || status === "A") continue;
      const removed = status === "D" ? 1 : Number(run("diff", "--numstat", `${base}...${head}`, "--", file).split("\t")[1] ?? 0);
      if (removed > 0) reasons.push(`${file}: ${rule.reason}`);
    }
    if (cfg.dependencyFiles.includes(file)) notes.push(`${file}: zmiana zależności, uzasadnij ją w opisie PR`);
  }
  return { decision: reasons.length ? "stop" : "auto", reasons: [...new Set(reasons)], notes, files: changed.length };
}

export const waitsForConsent = ({ decision }, labels) => (decision === "stop" || labels.includes(WAIT)) && !labels.includes(OK);

function globToRegExp(glob) {
  // Jedno przejście: wstawione fragmenty wyrażenia nie mogą być zamieniane drugi raz.
  const esc = glob.replace(/[.+^${}()|[\]\\?]/g, "\\$&");
  const map = { "**/": "(?:.*/)?", "**": ".*", "*": "[^/]*" };
  return new RegExp("^" + esc.replace(/\*\*\/|\*\*|\*/g, (m) => map[m]) + "$");
}
