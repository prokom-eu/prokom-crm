#!/usr/bin/env node
// Szybkie sprawdzenie w pętli pracy: tylko to, czego dotyczy zmiana. Cel: sekundy, nie minuty.
// Pełne sprawdzenie przed PR to zawsze `make check`.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { areasFor, changedFiles } from "./zmiany.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const started = Date.now();

function run(label, cmd, args, cwd) {
  console.log(`\n> ${label}`);
  // why: na Windows pnpm to plik .cmd, który uruchamia się tylko przez powłokę.
  const r = spawnSync(cmd, args, { cwd: join(ROOT, cwd), stdio: "inherit", shell: process.platform === "win32" && cmd === "pnpm" });
  if (r.status !== 0) {
    console.error(`\ncheck-fast: NIE przeszło (${label}).`);
    process.exit(r.status ?? 1);
  }
}

const areas = areasFor(changedFiles());
const files = areas.files ?? [];

if (areas.backend && existsSync(join(ROOT, "backend/pyproject.toml"))) {
  const py = files.filter((f) => f.startsWith("backend/") && f.endsWith(".py") && existsSync(join(ROOT, f))).map((f) => f.slice("backend/".length));
  if (py.length) {
    run("ruff (zmienione pliki)", "uv", ["run", "ruff", "check", ...py], "backend");
    run("format (zmienione pliki)", "uv", ["run", "ruff", "format", "--check", ...py], "backend");
  }
  // Testy tylko dotkniętych klocków. Zmiana rdzenia lub konfiguracji dotyczy wszystkich.
  const units = new Set();
  let wide = areas.files === null;
  for (const f of files) {
    const m = f.match(/^backend\/(apps\/[^/]+|core\/[^/]+)\//);
    if (m) units.add(m[1]);
    else if (/^backend\/(config|tests)\//.test(f) || /^shared\/test-vectors\//.test(f)) wide = true;
  }
  if ([...units].some((u) => u.startsWith("core/")) || units.size > 3) wide = true;
  const targets = wide ? [] : [...units].filter((u) => existsSync(join(ROOT, "backend", u)));
  if (wide || targets.length) run(`testy (${wide ? "wszystkie szybkie" : targets.join(", ")})`, "uv", ["run", "pytest", "-q", "-x", "-n", "auto", "-m", "not slow and not e2e", ...targets], "backend");
}

if (files.some((f) => f.startsWith("agent/"))) {
  run("ruff (agent)", "uv", ["run", "--locked", "ruff", "check", "."], "agent");
  run("format (agent)", "uv", ["run", "--locked", "ruff", "format", "--check", "."], "agent");
  run("mypy (agent)", "uv", ["run", "--locked", "mypy", "."], "agent");
  run("testy (agent)", "uv", ["run", "--locked", "pytest", "-q", "-x", "--no-cov"], "agent");
}

if (areas.frontend && existsSync(join(ROOT, "frontend/package.json"))) {
  run("eslint", "pnpm", ["lint"], "frontend");
  run("typy", "pnpm", ["typecheck"], "frontend");
  run("testy powiązane ze zmianą", "pnpm", ["vitest", "run", "--changed", "origin/main"], "frontend");
}

console.log(`\ncheck-fast: OK w ${((Date.now() - started) / 1000).toFixed(1)} s. Przed PR uruchom \`make check\`.`);
