// Tests that try to get private files past the guard (docs/21: every safeguard has a test that attacks it).
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { after, afterEach, before, beforeEach, test } from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
// why: when these tests run from inside a git hook, GIT_* would point at the real repository.
const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !k.startsWith("GIT_")));
Object.assign(env, { GIT_CONFIG_GLOBAL: join(tmpdir(), "no-such-gitconfig"), GIT_CONFIG_NOSYSTEM: "1" });

let template, base, repo;
const git = (...args) => execFileSync("git", args, { cwd: repo, env, encoding: "utf8", stdio: "pipe" });
const tryGit = (...args) => spawnSync("git", args, { cwd: repo, env, encoding: "utf8" });
const put = (path, text) => {
  mkdirSync(dirname(join(repo, path)), { recursive: true });
  writeFileSync(join(repo, path), text);
};
const commitWithoutHooks = (message) => git("-c", "core.hooksPath=none", "commit", "-qm", message);

// why: building a repository takes most of the time, so it is built once and copied for each test.
before(() => {
  template = base = mkdtempSync(join(tmpdir(), "blokada-"));
  repo = join(base, "repo");
  mkdirSync(repo);
  git("init", "-q", "-b", "main");
  git("config", "user.name", "Test");
  git("config", "user.email", "test@example.test");
  git("init", "-q", "--bare", join(base, "origin.git"));
  git("remote", "add", "origin", "../origin.git");
  for (const path of ["scripts/instaluj-hooki.mjs", "scripts/blokada-prywatne.mjs", "scripts/lib"]) {
    cpSync(join(root, path), join(repo, path), { recursive: true });
  }
  put(".gitignore", "prywatne/\n");
  put("prywatne/opracowania/krok-0.1.md", "private study\n");
  git("add", ".");
  commitWithoutHooks("start");
  git("push", "-q", "origin", "main");
});
beforeEach(() => {
  base = mkdtempSync(join(tmpdir(), "blokada-"));
  repo = join(base, "repo");
  cpSync(template, base, { recursive: true });
  // why: the installed path is absolute, so it belongs to one repository and cannot be copied.
  execFileSync("node", ["scripts/instaluj-hooki.mjs"], { cwd: repo, env, stdio: "pipe" });
});
after(() => rmSync(template, { recursive: true, force: true }));
afterEach(() => rmSync(base, { recursive: true, force: true }));

test("ordinary commit and push pass", () => {
  put("docs/a.md", "public\n");
  git("add", ".");
  git("commit", "-qm", "docs");
  git("push", "-q", "origin", "main");
});

test("commit of a force-added private file is stopped", () => {
  git("add", "-f", "prywatne/opracowania/krok-0.1.md");
  const result = tryGit("commit", "-m", "leak");
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /prywatne/);
});

test("commit of a private file copied elsewhere under another name is stopped", () => {
  put("docs/notes.md", "private study\n");
  git("add", ".");
  assert.notEqual(tryGit("commit", "-m", "leak").status, 0);
});

test("different letter case in the directory name does not help", () => {
  const blob = execFileSync("git", ["hash-object", "-w", "--stdin"], { cwd: repo, env, input: "x", encoding: "utf8" }).trim();
  git("update-index", "--add", "--cacheinfo", `100644,${blob},Prywatne/x.md`);
  assert.notEqual(tryGit("commit", "-m", "leak").status, 0);
});

test("push is stopped even if the private file was deleted in a later commit", () => {
  git("add", "-f", "prywatne/opracowania/krok-0.1.md");
  commitWithoutHooks("leak");
  git("rm", "-q", "--cached", "prywatne/opracowania/krok-0.1.md");
  commitWithoutHooks("remove");
  const result = tryGit("push", "origin", "main");
  assert.notEqual(result.status, 0);
  assert.match(result.stderr, /prywatne/);
});

test("push of a new branch is checked too", () => {
  git("switch", "-qc", "krok-x");
  put("docs/copy.md", "private study\n");
  git("add", ".");
  commitWithoutHooks("leak");
  assert.notEqual(tryGit("push", "-u", "origin", "krok-x").status, 0);
});

test("deleting a remote branch passes", () => {
  git("push", "-q", "origin", "main:old");
  git("push", "-q", "origin", "--delete", "old");
});

test("commit from a worktree sees private files of the main checkout", () => {
  git("worktree", "add", "-q", join(base, "wt"), "-b", "wt");
  writeFileSync(join(base, "wt", "copy.md"), "private study\n");
  execFileSync("git", ["add", "."], { cwd: join(base, "wt"), env });
  assert.notEqual(spawnSync("git", ["commit", "-m", "leak"], { cwd: join(base, "wt"), env }).status, 0);
});

test("a branch without the guard's files is guarded too", () => {
  git("switch", "-q", "--orphan", "old");
  put("docs/copy.md", "private study\n");
  git("add", "docs/copy.md");
  assert.notEqual(tryGit("commit", "-m", "leak").status, 0);
  commitWithoutHooks("leak");
  assert.notEqual(tryGit("push", "origin", "old").status, 0);
});

test("a missing private directory is said aloud, because copies cannot be recognised then", () => {
  rmSync(join(repo, "prywatne"), { recursive: true });
  put("docs/a.md", "public\n");
  git("add", ".");
  const result = tryGit("commit", "-m", "docs");
  assert.equal(result.status, 0);
  assert.match(result.stderr, /nie ma katalogu prywatne/);
});

test("tracked mode fails when a private file is already in the repository", () => {
  const run = () => spawnSync("node", ["scripts/blokada-prywatne.mjs", "tracked"], { cwd: repo, env }).status;
  assert.equal(run(), 0);
  git("add", "-f", "prywatne/opracowania/krok-0.1.md");
  assert.notEqual(run(), 0);
});

test("unknown mode is refused", () => {
  assert.notEqual(spawnSync("node", ["scripts/blokada-prywatne.mjs", "x"], { cwd: repo, env }).status, 0);
});
