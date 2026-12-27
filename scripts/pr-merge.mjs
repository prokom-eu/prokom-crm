#!/usr/bin/env node
// Klasyfikuje bieżącą gałąź (auto / stop) i doprowadza PR do scalenia.
//   node scripts/pr-merge.mjs --classify      wynik klasyfikacji jako JSON
//   node scripts/pr-merge.mjs <numer PR>      scala albo włącza automatyczne scalenie
// Zasady: docs/15-praca-autonomiczna.md. Lista ścieżek: infra/github/stop-paths.json.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const WAIT = "czeka-na-krystiana";
const OK = "zgoda-krystiana";
const sh = (cmd, args) => execFileSync(cmd, args, { cwd: ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
const tryJson = (cmd, args, fallback) => {
  try {
    return JSON.parse(sh(cmd, args));
  } catch {
    return fallback;
  }
};

function globToRegExp(glob) {
  // Jedno przejście: wstawione fragmenty wyrażenia nie mogą być zamieniane drugi raz.
  const esc = glob.replace(/[.+^${}()|[\]\\?]/g, "\\$&");
  const map = { "**/": "(?:.*/)?", "**": ".*", "*": "[^/]*" };
  return new RegExp("^" + esc.replace(/\*\*\/|\*\*|\*/g, (m) => map[m]) + "$");
}

function classify() {
  const cfg = JSON.parse(readFileSync(join(ROOT, "infra/github/stop-paths.json"), "utf8"));
  try { sh("git", ["fetch", "origin", "main", "--quiet"]); } catch { console.error("Uwaga: nie udało się pobrać origin/main, porównuję z ostatnim znanym stanem."); }
  const changed = sh("git", ["diff", "--no-renames", "--name-status", "origin/main...HEAD"]).split("\n").filter(Boolean)
    .map((line) => { const [status, ...rest] = line.split("\t"); return { status, file: rest.join("\t") }; });
  const reasons = [], notes = [];
  for (const { status, file } of changed) {
    for (const rule of cfg.paths) {
      if (!globToRegExp(rule.pattern).test(file)) continue;
      // why: krok, który dopiero tworzy plik w chronionym miejscu, nie zmienia niczego, co już działa.
      if (rule.onlyExisting && status === "A") continue;
      reasons.push(`${file}: ${rule.reason}`);
    }
    if (/\/migrations\/\d{4}_.*\.py$/.test(file) && status !== "D" && existsSync(join(ROOT, file))) {
      const body = readFileSync(join(ROOT, file), "utf8");
      const hit = cfg.migrationOperations.filter((op) => new RegExp(`\\bmigrations\\.${op}\\b`).test(body));
      // Do pierwszych prawdziwych danych (liveData: false) taka migracja niczego nie niszczy, więc tylko o niej informujemy.
      if (hit.length) (cfg.liveData ? reasons : notes).push(`${file}: migracja zmienia istniejące dane lub kolumny (${hit.join(", ")})`);
    }
    if (/\/migrations\/\d{4}_.*\.py$/.test(file) && (status === "M" || status === "D")) reasons.push(`${file}: zmiana migracji, która jest już na main`);
    for (const rule of cfg.appendOnly ?? []) {
      if (!globToRegExp(rule.pattern).test(file) || status === "A") continue;
      const removed = status === "D" ? 1 : Number(sh("git", ["diff", "--numstat", "origin/main...HEAD", "--", file]).split("\t")[1] ?? 0);
      if (removed > 0) reasons.push(`${file}: ${rule.reason}`);
    }
    if (cfg.dependencyFiles.includes(file)) notes.push(`${file}: zmiana zależności, uzasadnij ją w opisie PR`);
  }
  return { decision: reasons.length ? "stop" : "auto", reasons: [...new Set(reasons)], notes, files: changed.length };
}

function hasRequiredChecks() {
  const rules = tryJson("gh", ["api", "repos/{owner}/{repo}/rules/branches/main"], []);
  return rules.some((r) => r.type === "required_status_checks" && (r.parameters?.required_status_checks ?? []).length > 0);
}

function gh(args) {
  return spawnSync("gh", args, { cwd: ROOT, stdio: "inherit" }).status ?? 1;
}

const arg = process.argv[2];
if (!arg) {
  console.error("Użycie: node scripts/pr-merge.mjs --classify | <numer PR>");
  process.exit(64);
}
let result;
try {
  result = classify();
} catch (error) {
  console.error(`Nie udało się porównać gałęzi z origin/main (${String(error.message).split("\n")[0]}). Sprawdź, czy repozytorium ma zdalne origin z gałęzią main.`);
  process.exit(1);
}
if (arg === "--classify") {
  console.log(JSON.stringify(result, null, 2));
  process.exit(0);
}

const pr = tryJson("gh", ["pr", "view", arg, "--json", "number,state,isDraft,labels,headRefName,title"], null);
if (!pr) { console.error(`Nie znaleziono PR ${arg}.`); process.exit(1); }
// Squash bierze tytuł PR jako komunikat commita, więc tytuł musi być w formacie Conventional Commits.
const TITLE = /^(feat|fix|refactor|perf|test|docs|build|ci|chore|revert)(\([a-z0-9-]+\))?!?: \S.{2,}$/;
if (!TITLE.test(pr.title)) {
  console.error(`Tytuł PR nie jest w formacie Conventional Commits: "${pr.title}". Popraw: gh pr edit ${pr.number} --title "feat(zakres): opis po polsku"`);
  process.exit(1);
}
const labels = pr.labels.map((l) => l.name);
if (pr.state !== "OPEN") { console.log(`PR #${pr.number} ma stan ${pr.state}. Nic do zrobienia.`); process.exit(0); }
if (pr.isDraft) { console.error("PR jest szkicem. Oznacz go jako gotowy (gh pr ready) albo dokończ pracę."); process.exit(1); }

if ((result.decision === "stop" || labels.includes(WAIT)) && !labels.includes(OK)) {
  if (!labels.includes(WAIT)) gh(["pr", "edit", String(pr.number), "--add-label", WAIT]);
  console.log(`PR #${pr.number} czeka na Krystiana i nie zostanie scalony:`);
  for (const r of result.reasons) console.log(`  - ${r}`);
  process.exit(3);
}
for (const n of result.notes) console.log(`Uwaga: ${n}`);

if (hasRequiredChecks()) {
  // Repozytorium wymaga sprawdzeń: GitHub scali PR sam, gdy przejdą. Nie czekamy.
  const code = gh(["pr", "merge", String(pr.number), "--auto", "--squash", "--delete-branch"]);
  console.log(code === 0 ? `PR #${pr.number}: automatyczne scalenie włączone. GitHub scali go po zielonych sprawdzeniach.` : "Nie udało się włączyć automatycznego scalenia.");
  process.exit(code);
}

// Bez wymaganych sprawdzeń `--auto` scaliłby od razu, więc czekamy na wynik sami.
console.log("Repozytorium nie ma wymaganych sprawdzeń (brak reguły gałęzi). Czekam na wynik CI, zanim scalę.");
let seen = false;
for (let i = 0; i < 24 && !seen; i++) {
  const checks = tryJson("gh", ["pr", "checks", String(pr.number), "--json", "name,state"], []);
  seen = checks.length > 0;
  if (!seen) spawnSync(process.execPath, ["-e", "setTimeout(()=>{},5000)"]);
}
if (!seen) { console.error("Po 2 minutach nie ma żadnych sprawdzeń. Nie scalam PR bez CI."); process.exit(1); }
if (gh(["pr", "checks", String(pr.number), "--watch", "--fail-fast"]) !== 0) {
  console.error("Sprawdzenia nie przeszły. Użyj /napraw-ci.");
  process.exit(1);
}
process.exit(gh(["pr", "merge", String(pr.number), "--squash", "--delete-branch"]));
