#!/usr/bin/env node
// Jednorazowe ustawienie repozytorium na GitHubie. Uruchamia Krystian, nie Claude Code.
//   node scripts/ustaw-repo.mjs          pokazuje, co zostanie zrobione
//   node scripts/ustaw-repo.mjs --tak    wykonuje
//   node scripts/ustaw-repo.mjs --regula [--tak]   tylko reguła gałęzi main (po zmianie ruleset-main.json)
// Wymaga: gh zalogowanego na koncie z prawem administratora repozytorium.
// Reguła gałęzi (ruleset) w prywatnym repozytorium organizacji działa w planie GitHub Team
// (https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets).
// Bez niej skrypt pr-merge.mjs sam czeka na CI przed scaleniem, ale GitHub niczego nie wymusza.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const APPLY = process.argv.includes("--tak");
const ONLY_RULE = process.argv.includes("--regula");
const RULESETS = "repos/{owner}/{repo}/rulesets";

// why: drugie POST założyłoby drugą regułę obok starej, więc istniejącą podmieniamy.
function ruleStep() {
  const r = spawnSync("gh", ["api", RULESETS, "--jq", '.[] | select(.name == "main" and .source_type == "Repository") | .id'], { cwd: ROOT, encoding: "utf8" });
  const ids = (r.stdout ?? "").split("\n").filter(Boolean);
  if (r.status !== 0 || ids.length > 1) {
    console.error("Nie udało się ustalić, która reguła main istnieje. Niczego nie zmieniam.");
    process.exit(1);
  }
  const target = ids.length ? ["--method", "PUT", `${RULESETS}/${ids[0]}`] : ["--method", "POST", RULESETS];
  return ["Reguła gałęzi main: tylko PR i wymagane sprawdzenia z infra/github/ruleset-main.json",
    ["api", ...target, "--input", "infra/github/ruleset-main.json"]];
}

const steps = [
  ["Scalanie tylko przez squash, automatyczne scalanie, usuwanie gałęzi po scaleniu",
    ["repo", "edit", "--enable-auto-merge", "--delete-branch-on-merge", "--enable-squash-merge", "--enable-merge-commit=false", "--enable-rebase-merge=false"]],
  ["Etykieta: czeka-na-krystiana", ["label", "create", "czeka-na-krystiana", "--color", "B60205", "--description", "Zmiana z listy stop. Nie scalać bez decyzji Krystiana.", "--force"]],
  ["Etykieta: zgoda-krystiana", ["label", "create", "zgoda-krystiana", "--color", "0E8A16", "--description", "Krystian przeczytał i pozwala scalić. Nadaje tylko Krystian.", "--force"]],
  ["Etykieta: main-czerwony", ["label", "create", "main-czerwony", "--color", "D93F0B", "--description", "Sprawdzenia na main nie przechodzą. Najwyższy priorytet.", "--force"]],
  ["Etykieta: niestabilny-test", ["label", "create", "niestabilny-test", "--color", "FBCA04", "--description", "Test raz przechodzi, raz nie.", "--force"]],
  ["Komentarze, zgłoszenia i PR tylko od współpracowników przez 6 miesięcy (repozytorium publiczne)",
    ["api", "--method", "PUT", "repos/{owner}/{repo}/interaction-limits", "-f", "limit=collaborators_only", "-f", "expiry=six_months"]],
  ["Skan sekretów z blokadą przy wypchnięciu", ["repo", "edit", "--enable-secret-scanning", "--enable-secret-scanning-push-protection"]],
  ["Alerty o podatnych bibliotekach", ["api", "--method", "PUT", "repos/{owner}/{repo}/vulnerability-alerts"]],
  ["Automatyczne PR z poprawkami bezpieczeństwa", ["api", "--method", "PUT", "repos/{owner}/{repo}/automated-security-fixes"]],
  ["Prywatne zgłaszanie luk", ["api", "--method", "PUT", "repos/{owner}/{repo}/private-vulnerability-reporting"]],
  ["Analiza kodu CodeQL", ["api", "--method", "PATCH", "repos/{owner}/{repo}/code-scanning/default-setup", "-f", "state=configured"]],
  // why: the organization allows only selected actions, so a repository cannot switch to "all".
  // pnpm/action-setup has to be allowed in the organization settings (docs/16, S1).
  ["GitHub Actions: tylko akcje przypięte do commita", ["api", "--method", "PUT", "repos/{owner}/{repo}/actions/permissions", "-F", "enabled=true", "-f", "allowed_actions=selected", "-F", "sha_pinning_required=true"]],
  ["GitHub Actions: domyślnie tylko odczyt, bez zatwierdzania PR", ["api", "--method", "PUT", "repos/{owner}/{repo}/actions/permissions/workflow", "-f", "default_workflow_permissions=read", "-F", "can_approve_pull_request_reviews=false"]],
  ruleStep(),
];

console.log(APPLY ? "Ustawiam repozytorium:\n" : "Podgląd (dodaj --tak, żeby wykonać):\n");
let failed = 0;
for (const [what, args] of ONLY_RULE ? steps.slice(-1) : steps) {
  console.log(`- ${what}\n    gh ${args.join(" ")}`);
  if (!APPLY) continue;
  const r = spawnSync("gh", args, { cwd: ROOT, encoding: "utf8" });
  if (r.status !== 0) {
    failed += 1;
    console.log(`    NIE UDAŁO SIĘ: ${(r.stderr || r.stdout || "").trim().split("\n")[0]}`);
  }
}
if (APPLY) {
  console.log(failed ? `\n${failed} kroków nie przeszło. Jeśli nie przeszła reguła gałęzi, sprawdź plan organizacji (docs/13-ci-cd-i-pr.md §6).` : "\nGotowe.");
  console.log("Sprawdź: gh api repos/{owner}/{repo}/rules/branches/main");
}
