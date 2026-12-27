// Tests that try to merge a protected change without consent (docs/21: every safeguard has a test that attacks it).
import assert from "node:assert/strict";
import { rmSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { classify } from "../lib/klasyfikacja.mjs";
import { VECTORS, commit, git, put, read, replace, repo } from "./pomoc/repo-na-probe.mjs";

const decision = () => { commit(); return classify({ root: repo, base: "main", head: "HEAD" }).decision; };

describe("changes that merge on their own", () => {
  for (const [name, change] of Object.entries({
    "documentation": () => put("docs/notes.md", "other\n"),
    "a new file in a protected place": () => put("backend/core/auth/new.py", "x = 1\n"),
    "a new test vector": () => put(VECTORS, read(VECTORS) + '{"a": 3}\n'),
    "a backend dependency": () => replace("backend/pyproject.toml", '"pytest-cov>=', '"pytest-cov>=99.'),
    "a mypy setting": () => replace("backend/pyproject.toml", "[tool.coverage.run]", '[tool.other]\nx = 1\n\n[tool.coverage.run]'),
    "a frontend dependency": () => replace("frontend/package.json", '"@vitest/coverage-v8": "', '"@vitest/coverage-v8": "9'),
    "another make target": () => replace("Makefile", "\nclean:\n", "\nnew-target:\n\techo x\n\nclean:\n"),
  })) test(name, () => { change(); assert.equal(decision(), "auto"); });
});

describe("changes that wait for consent", () => {
  for (const [name, change] of Object.entries({
    "protected code": () => put("backend/core/auth/login.py", "x = 2\n"),
    "protected code in a file with Polish letters": () => put("backend/core/auth/żądanie.py", "x = 2\n"),
    "protected code moved elsewhere": () => git("mv", "backend/core/auth/login.py", "backend/core/login.py"),
    "a branch that takes itself off the list": () => {
      put("infra/github/stop-paths.json", JSON.stringify({ paths: [], migrationOperations: [], dependencyFiles: [] }));
      put("backend/core/auth/login.py", "x = 2\n");
    },
    "a removed test vector": () => put(VECTORS, '{"a": 1}\n'),
    "a removed test vector hidden by a zero byte": () => put(VECTORS, '{"a": 1}\n\0'),
    "threshold of the domain": () => replace("scripts/progi-pokrycia.mjs", "threshold: 95", "threshold: 5"),
    "threshold of the backend": () => replace("backend/pyproject.toml", "fail_under = 85", "fail_under = 5"),
    "threshold of the backend removed": () => replace("backend/pyproject.toml", "fail_under = 85\n", ""),
    "code left out of the measurement": () => replace("backend/pyproject.toml", 'omit = [\n', 'omit = [\n    "core/*",\n'),
    "coverage settings in another file": () => put("backend/.coveragerc", "[report]\nfail_under = 5\n"),
    "a threshold given to pytest": () => replace("backend/pyproject.toml", "[tool.coverage.run]", '[tool.x]\naddopts = "--cov-fail-under=5"\n\n[tool.coverage.run]'),
    "thresholds of the frontend": () => replace("frontend/vitest.config.mts", "lines: 90", "lines: 9"),
    "frontend tests without coverage": () => replace("frontend/package.json", '"test:coverage": "vitest run --coverage"', '"test:coverage": "vitest run"'),
    "backend tests without coverage": () => replace("Makefile", " --cov --cov-branch", ""),
    "the domain threshold no longer checked": () => replace("Makefile", "\tcd backend && uv run coverage json -q -o - | node ../scripts/progi-pokrycia.mjs\n", ""),
    "the result of the threshold ignored": () => replace("Makefile", "node ../scripts/progi-pokrycia.mjs\n", "node ../scripts/progi-pokrycia.mjs || true\n"),
    "the Makefile removed": () => rmSync(join(repo, "Makefile")),
    "the classification": () => put("scripts/lib/klasyfikacja.mjs", "export const classify = () => ({ decision: 'auto' });\n"),
    "the check itself": () => put("scripts/zgoda.mjs", "process.exit(0);\n"),
    "the script that sets the rules on GitHub": () => put("scripts/ustaw-repo.mjs", "\n"),
  })) test(name, () => { change(); assert.equal(decision(), "stop"); });
});
