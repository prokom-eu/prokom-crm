// A small repository with the real guarded files, for tests that attack the merge rules.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { after, before, beforeEach } from "node:test";
import { fileURLToPath } from "node:url";

export const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
// why: when these tests run from inside a git hook, GIT_* would point at the real repository.
for (const name of Object.keys(process.env)) if (name.startsWith("GIT_")) delete process.env[name];
Object.assign(process.env, { GIT_CONFIG_GLOBAL: join(tmpdir(), "no-such-gitconfig"), GIT_CONFIG_NOSYSTEM: "1" });

// why: real files, so the test also notices when a threshold moves to a place nobody guards.
const REAL_FILES = [
  "Makefile", "backend/pyproject.toml", "frontend/package.json", "frontend/vitest.config.mts",
  "infra/github/stop-paths.json", "scripts/progi-pokrycia.mjs", "scripts/pr-merge.mjs", "scripts/ustaw-repo.mjs",
  "scripts/zgoda.mjs", "scripts/lib", "scripts/tests",
];
export const MIGRATION = "backend/apps/x/migrations/0001_initial.py";
export const VECTORS = "shared/test-vectors/money.jsonl";
export let repo;
export const git = (...args) => execFileSync("git", args, { cwd: repo, encoding: "utf8", stdio: "pipe" }).trim();
export const read = (path) => readFileSync(join(repo, path), "utf8");
export const put = (path, text) => {
  mkdirSync(dirname(join(repo, path)), { recursive: true });
  writeFileSync(join(repo, path), text);
};
export const replace = (path, before, after) => {
  assert.ok(read(path).includes(before), `${path} no longer contains: ${before}`);
  put(path, read(path).replace(before, after));
};
export const commit = () => { git("add", "-A"); git("commit", "-qm", "change"); };

before(() => {
  repo = mkdtempSync(join(tmpdir(), "zgoda-"));
  git("init", "-q", "-b", "main");
  git("config", "user.name", "Test");
  git("config", "user.email", "test@example.test");
  git("config", "core.autocrlf", "false");
  for (const path of REAL_FILES) cpSync(join(root, path), join(repo, path), { recursive: true });
  put("backend/core/auth/login.py", "x = 1\n");
  put("backend/core/auth/żądanie.py", "x = 1\n");
  put(MIGRATION, "x = 1\n");
  put(VECTORS, '{"a": 1}\n{"a": 2}\n');
  put("docs/notes.md", "notes\n");
  commit();
});
after(() => rmSync(repo, { recursive: true, force: true }));
beforeEach(() => git("checkout", "-q", "-f", "-B", "change", "main"));
