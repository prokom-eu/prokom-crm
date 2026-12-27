#!/usr/bin/env node
// Zatrzymuje commit i wypchnięcie treści z katalogu prywatne/ (repozytorium jest publiczne, ADR 0011).
// Tryby: pre-commit, pre-push (hooki z scripts/instaluj-hooki.mjs) oraz tracked (make check-secrets, także w CI).
// Rozpoznaje plik po ścieżce i po treści, więc kopia pod inną nazwą też nie przejdzie.
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { git, mainCheckout } from "./lib/repo.mjs";

const PRIVATE_PATH = /(^|\/)prywatne\//i;
const NO_COMMIT = /^0+$/;

function privateBlobs() {
  const root = mainCheckout();
  const dir = join(root, "prywatne");
  if (!existsSync(dir)) {
    if (mode !== "tracked") console.error(`blokada-prywatne: uwaga, nie ma katalogu prywatne/ w ${root}. Sprawdzam same ścieżki, bez kopii.`);
    return new Set();
  }
  const files = readdirSync(dir, { recursive: true })
    .map((name) => join(dir, name))
    .filter((path) => statSync(path).isFile() && statSync(path).size > 0)
    .map((path) => relative(root, path).replaceAll("\\", "/"));
  if (!files.length) return new Set();
  // why: --stdin-paths applies the same line-ending rules as `git add`, so the hashes are comparable.
  const hashes = git(["hash-object", "--stdin-paths"], { cwd: root, input: files.join("\n") + "\n" });
  return new Set(hashes.trim().split("\n"));
}

const parseRaw = (raw) => {
  const parts = raw.split("\0").filter(Boolean);
  const entries = [];
  for (let i = 0; i + 1 < parts.length; i += 2) entries.push({ blob: parts[i].split(" ")[3], path: parts[i + 1] });
  return entries;
};

const stagedEntries = () => parseRaw(git(["diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=d", "-z"]));

const trackedEntries = () =>
  git(["ls-files", "-s", "-z"]).split("\0").filter(Boolean).map((line) => {
    const [meta, path] = line.split("\t");
    return { blob: meta.split(" ")[1], path };
  });

function pushedEntries() {
  const remote = process.argv[3];
  const lines = readFileSync(0, "utf8").split("\n").filter(Boolean);
  return lines.flatMap((line) => {
    const local = line.split(" ")[1];
    if (NO_COMMIT.test(local)) return []; // why: deleting a remote branch sends no content.
    // why: every commit is checked, because a file removed later still stays in the public history.
    return git(["-c", "core.quotePath=false", "rev-list", "--objects", local, "--not", `--remotes=${remote}`])
      .split("\n").filter((row) => row.includes(" "))
      .map((row) => ({ blob: row.slice(0, row.indexOf(" ")), path: row.slice(row.indexOf(" ") + 1) }));
  });
}

const MODES = { "pre-commit": stagedEntries, "pre-push": pushedEntries, tracked: trackedEntries };

const mode = process.argv[2];
if (!Object.hasOwn(MODES, mode)) {
  console.error(`blokada-prywatne: nieznany tryb „${mode}”. Dostępne: ${Object.keys(MODES).join(", ")}.`);
  process.exit(2);
}
const blobs = privateBlobs();
const leaks = MODES[mode]().filter(({ blob, path }) => PRIVATE_PATH.test(path) || blobs.has(blob));
if (leaks.length) {
  console.error("blokada-prywatne: zatrzymane. Te pliki pochodzą z prywatne/, a repozytorium jest publiczne:");
  for (const path of new Set(leaks.map((leak) => leak.path))) console.error(`  ${path}`);
  console.error("Wyjmij je z commita (git restore --staged <plik>). Jeśli są w starszym commicie, nie wypychaj tej gałęzi.");
  process.exit(1);
}
