// Tests that try to merge a protected change without consent (docs/21: every safeguard has a test that attacks it).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { setRule } from "../lib/regula.mjs";
import { commit, git, put, repo, root } from "./pomoc/repo-na-probe.mjs";

describe("the required check", () => {
  const check = (labels, head = "HEAD") => {
    git("update-ref", "refs/remotes/origin/main", "main");
    const env = { ...process.env, LABELS: typeof labels === "string" ? labels : JSON.stringify(labels) };
    return spawnSync(process.execPath, ["scripts/zgoda.mjs", head], { cwd: repo, env, encoding: "utf8" });
  };
  const protectedChange = () => { put("backend/core/auth/login.py", "x = 2\n"); commit(); };
  const ordinaryChange = () => { put("docs/notes.md", "other\n"); commit(); };

  test("passes an ordinary change without anybody", () => {
    ordinaryChange();
    assert.equal(check([]).status, 0);
  });
  test("stops a protected change also when nobody has labelled it yet", () => {
    protectedChange();
    const { status, stdout } = check([]);
    assert.equal(status, 1);
    assert.match(stdout, /backend\/core\/auth\/login\.py/);
  });
  test("is not deceived by a tag that pretends to be main", () => {
    protectedChange();
    git("tag", "origin/main");
    try {
      assert.equal(check([]).status, 1);
    } finally {
      git("tag", "-d", "origin/main");
    }
  });
  test("stops an ordinary change that was set aside by hand", () => {
    ordinaryChange();
    assert.equal(check(["czeka-na-krystiana"]).status, 1);
  });
  test("passes a protected change with consent", () => {
    protectedChange();
    assert.equal(check(["zgoda-krystiana"]).status, 0);
    assert.equal(check(["czeka-na-krystiana", "zgoda-krystiana"]).status, 0);
  });
  for (const labels of ["", "{}", "null", '"zgoda-krystiana"', "not json"]) {
    test(`stops when labels cannot be read: ${labels || "empty"}`, () => {
      ordinaryChange();
      assert.equal(check(labels).status, 1);
    });
  }
  test("stops when the commit is not available", () => {
    ordinaryChange();
    assert.equal(check([], "0".repeat(40)).status, 1);
    assert.equal(check([], "").status, 1);
  });
});

describe("the rules of main", () => {
  const { rules } = JSON.parse(readFileSync(join(root, "infra/github/ruleset-main.json"), "utf8"));
  const required = rules.find((rule) => rule.type === "required_status_checks").parameters.required_status_checks;
  const workflows = join(root, ".github/workflows");

  test("require consent and the result of CodeQL", () => {
    const contexts = required.map((check) => check.context);
    assert.deepEqual(contexts.sort(), ["CodeQL", "api-contract", "backend", "frontend", "secrets", "zgoda"]);
  });
  test("replace the existing rule instead of adding a second one", () => {
    assert.deepEqual(setRule("7\n").slice(1, 4), ["--method", "PUT", "repos/{owner}/{repo}/rulesets/7"]);
    assert.deepEqual(setRule("").slice(1, 4), ["--method", "POST", "repos/{owner}/{repo}/rulesets"]);
    assert.throws(() => setRule("7\n8\n"));
  });
  test("take the consent check from main and repeat it after every label", () => {
    const text = readFileSync(join(workflows, "zgoda.yml"), "utf8").replace(/^\s*#.*$/gm, "");
    assert.match(text, /^  pull_request_target:/m);
    assert.doesNotMatch(text, /^  pull_request:/m);
    assert.match(text, /types: \[opened, reopened, synchronize, labeled, unlabeled\]/);
    assert.deepEqual(text.match(/^\s+ref: .*$/gm).map((line) => line.trim()), ["ref: main"]);
    assert.doesNotMatch(text, /: write/);
  });
  test("name only jobs that exist, because a missing one blocks every pull request", () => {
    const text = readdirSync(workflows).map((file) => readFileSync(join(workflows, file), "utf8")).join("\n");
    const GITHUB_ACTIONS = 15368;
    for (const { context } of required.filter((check) => check.integration_id === GITHUB_ACTIONS)) {
      assert.match(text, new RegExp(`^    name: ${context}$`, "m"));
    }
  });
});
