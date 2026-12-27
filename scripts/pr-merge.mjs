#!/usr/bin/env node
// Klasyfikuje bieżącą gałąź (auto / stop) i doprowadza PR do scalenia.
//   node scripts/pr-merge.mjs --classify      wynik klasyfikacji jako JSON
//   node scripts/pr-merge.mjs <numer PR>      scala albo włącza automatyczne scalenie
// Zasady: docs/15-praca-autonomiczna.md. Lista ścieżek: infra/github/stop-paths.json.
import { execFileSync, spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { classify, WAIT, waitsForConsent } from "./lib/klasyfikacja.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const sh = (cmd, args) => execFileSync(cmd, args, { cwd: ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
const tryJson = (cmd, args, fallback) => {
  try {
    return JSON.parse(sh(cmd, args));
  } catch {
    return fallback;
  }
};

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
try { sh("git", ["fetch", "origin", "main", "--quiet"]); } catch { console.error("Uwaga: nie udało się pobrać origin/main, porównuję z ostatnim znanym stanem."); }
let result;
try {
  result = classify({ root: ROOT });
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

if (waitsForConsent(result, labels)) {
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
