// Decyduje, czy gałąź może scalić się sama, czy czeka na Krystiana (docs/15-praca-autonomiczna.md).
import { git } from "./repo.mjs";

export const WAIT = "czeka-na-krystiana";
export const OK = "zgoda-krystiana";
const CONFIG = "infra/github/stop-paths.json";
const MIGRATION = /\/migrations\/\d{4}_.*\.py$/s;
// why: pełna nazwa, bo samo „origin/main” git czyta najpierw jako tag, a tag może wskazywać na PR.
const MAIN = "refs/remotes/origin/main";

export function classify({ root, base = MAIN, head = "HEAD" }) {
  const run = (...args) => git(args, { cwd: root, stdio: ["ignore", "pipe", "pipe"] });
  const show = (ref, file) => run("show", `${ref}:${file}`);
  // why: lista z main, żeby gałąź nie mogła się z niej sama wykreślić.
  const cfg = JSON.parse(show(base, CONFIG));
  const changed = changedFiles(run("diff", "--no-renames", "--name-status", "-z", `${base}...${head}`));
  // why: od miejsca rozejścia, żeby zmiana progu na main nie obciążała gałęzi, która go nie dotyka.
  const start = run("merge-base", base, head).trim();
  const reasons = [], notes = [];
  for (const { status, file } of changed) {
    for (const rule of cfg.paths) {
      if (!globToRegExp(rule.pattern).test(file)) continue;
      // why: krok, który dopiero tworzy plik w chronionym miejscu, nie zmienia niczego, co już działa.
      if (rule.onlyExisting && status === "A") continue;
      reasons.push(`${file}: ${rule.reason}`);
    }
    for (const rule of cfg.parts ?? []) {
      if (rule.file !== file) continue;
      const part = (ref, missing) => (missing ? null : protectedLines(show(ref, file), rule));
      if (part(start, status === "A") !== part(head, status === "D")) reasons.push(`${file}: ${rule.reason}`);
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
      // why: dla pliku binarnego git podaje „-” zamiast liczby, a wtedy nie wiadomo, co ubyło.
      if (removed !== 0) reasons.push(`${file}: ${rule.reason}`);
    }
    if (cfg.dependencyFiles.includes(file)) notes.push(`${file}: zmiana zależności, uzasadnij ją w opisie PR`);
  }
  return { decision: reasons.length ? "stop" : "auto", reasons: [...new Set(reasons)], notes, files: changed.length };
}

export const waitsForConsent = ({ decision }, labels) => (decision === "stop" || labels.includes(WAIT)) && !labels.includes(OK);

// why: -z, bo bez tego git zapisuje polskie litery w nazwie jako kody i ścieżka nie pasuje do listy.
function changedFiles(output) {
  const fields = output.split("\0");
  return Array.from({ length: Math.floor(fields.length / 2) }, (_, i) => ({ status: fields[2 * i], file: fields[2 * i + 1] }));
}

// Wiersze pasujące do `lines` oraz całe sekcje TOML, których nagłówek pasuje do `section`.
function protectedLines(text, { lines, section }) {
  let inside = false;
  return text.split(/\r?\n/).filter((line) => {
    if (section && line.startsWith("[")) inside = new RegExp(section).test(line);
    return inside || new RegExp(lines).test(line);
  }).join("\n");
}

function globToRegExp(glob) {
  // Jedno przejście: wstawione fragmenty wyrażenia nie mogą być zamieniane drugi raz.
  const esc = glob.replace(/[.+^${}()|[\]\\?]/g, "\\$&");
  // why: „katalog/**” pasuje też do samego katalogu, bo może go zastąpić plik albo dowiązanie.
  const map = { "/**": "(?:/.*)?", "**/": "(?:.*/)?", "**": ".*", "*": "[^/]*" };
  // why: flaga `s`, bo bez niej kropka nie pasuje do znaku końca wiersza w nazwie pliku.
  return new RegExp("^" + esc.replace(/\/\*\*$|\*\*\/|\*\*|\*/g, (m) => map[m]) + "$", "s");
}
