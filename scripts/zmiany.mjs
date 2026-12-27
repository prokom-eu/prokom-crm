#!/usr/bin/env node
// Które obszary repozytorium zmienia bieżąca gałąź względem main?
//   node scripts/zmiany.mjs                  JSON na stdout (lokalnie)
//   node scripts/zmiany.mjs --github <obszar>  w CI: zapisuje run=true|false do $GITHUB_OUTPUT
// Obszary: backend, frontend, contract. Sprawdzenie `secrets` biegnie zawsze.
// Zasada bezpieczeństwa: przy każdej wątpliwości albo błędzie wynik to „sprawdź wszystko”.
import { execFileSync } from "node:child_process";
import { appendFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const sh = (cmd, args) => execFileSync(cmd, args, { cwd: ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
const lines = (text) => text.split("\n").map((l) => l.trim()).filter(Boolean);

// Zmiana w tych miejscach może zepsuć wszystko, więc uruchamia komplet sprawdzeń.
const EVERYTHING = [/^Makefile$/, /^\.github\/workflows\//, /^scripts\//, /^infra\/compose/, /^\.secrets\.baseline$/];
const AREAS = {
  backend: [/^backend\//, /^agent\//, /^asystent\//, /^shared\/test-vectors\//],
  frontend: [/^frontend\//, /^shared\/openapi\.yaml$/, /^shared\/test-vectors\//],
  contract: [/^backend\//, /^shared\/openapi\.yaml$/],
};

export function changedFiles() {
  const pr = process.env.PR_NUMBER;
  if (process.env.GITHUB_ACTIONS === "true") {
    if (!pr) return null; // push do main, harmonogram, ręczne uruchomienie: wszystko
    const out = sh("gh", ["api", "--paginate", `repos/${process.env.GITHUB_REPOSITORY}/pulls/${pr}/files`, "--jq", ".[] | .filename, (.previous_filename // empty)"]);
    return lines(out);
  }
  try { sh("git", ["fetch", "origin", "main", "--quiet"]); } catch { /* bez sieci porównujemy z ostatnim znanym main */ }
  const committed = lines(sh("git", ["diff", "--name-only", "origin/main...HEAD"]));
  // why: wiersz statusu zaczyna się od dwóch znaków stanu i spacji, więc nie wolno go przycinać z lewej.
  const working = sh("git", ["status", "--porcelain", "--untracked-files=all"]).split("\n").filter(Boolean).map((l) => l.slice(3).split(" -> ").pop().trim());
  return [...new Set([...committed, ...working])];
}

export function areasFor(files) {
  if (files === null) return { backend: true, frontend: true, contract: true, files: null, reason: "pełny przebieg" };
  const everything = files.some((f) => EVERYTHING.some((re) => re.test(f)));
  const result = { files, reason: everything ? "zmiana w plikach wspólnych" : "według ścieżek" };
  for (const [area, patterns] of Object.entries(AREAS)) result[area] = everything || files.some((f) => patterns.some((re) => re.test(f)));
  return result;
}

function main() {
  let result;
  try {
    result = areasFor(changedFiles());
  } catch (error) {
    result = { backend: true, frontend: true, contract: true, files: null, reason: `nie udało się ustalić zmian (${String(error.message).split("\n")[0]}), sprawdzam wszystko` };
  }
  const i = process.argv.indexOf("--github");
  if (i < 0) {
    console.log(JSON.stringify(result, null, 2));
    return;
  }
  const area = process.argv[i + 1];
  if (!(area in AREAS)) { console.error(`Nieznany obszar: ${area}`); process.exit(64); }
  console.log(`Obszar ${area}: ${result[area] ? "sprawdzam" : "bez zmian, pomijam"} (${result.reason}).`);
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `run=${result[area]}\n`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) main();
