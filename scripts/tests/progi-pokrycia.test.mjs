import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, symlinkSync, unlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { failures } from "../progi-pokrycia.mjs";

const file = (lines, coveredLines, branches, coveredBranches) => ({
  summary: { num_statements: lines, covered_lines: coveredLines, num_branches: branches, covered_branches: coveredBranches },
});
const MONEY = { "core/domain/money.py": file(10, 10, 4, 4) };

test("full coverage passes", () => {
  assert.deepEqual(failures(MONEY), []);
});

test("many covered lines do not hide uncovered branches", () => {
  const files = { ...MONEY, "apps/offers/domain/rules.py": file(1000, 1000, 40, 30) };

  assert.deepEqual(failures(files), ["domena: gałęzie 77.2%, próg 95%"]);
});

test("domain lines have their own threshold", () => {
  const files = { ...MONEY, "apps/offers/domain/rules.py": file(90, 80, 0, 0) };

  assert.deepEqual(failures(files), ["domena: linie 90.0%, próg 95%"]);
});

test("one missed branch in money is enough to fail, also in a large file", () => {
  const files = { "apps/offers/domain/pricing.py": file(5000, 5000, 3000, 2999), ...MONEY };

  assert.deepEqual(failures(files), ["pieniądze: gałęzie 99.9%, próg 100%"]);
});

test("paths written on Windows are recognised", () => {
  assert.deepEqual(failures({ "core\\domain\\money.py": file(10, 10, 4, 3) }), [
    "domena: gałęzie 75.0%, próg 95%",
    "pieniądze: gałęzie 75.0%, próg 100%",
  ]);
});

test("code outside the domain does not count", () => {
  assert.deepEqual(failures({ ...MONEY, "core/api/views.py": file(10, 0, 10, 0), "apps/offers/domain_events.py": file(10, 0, 0, 0) }), []);
});

test("a group without files fails, because a mistyped path would switch the threshold off", () => {
  assert.deepEqual(failures({ "core/api/views.py": file(1, 1, 0, 0) }), ["domena: brak plików w raporcie", "pieniądze: brak plików w raporcie"]);
});

test("a report without branch data fails, because nobody measured the branches", () => {
  const { num_branches, covered_branches, ...linesOnly } = file(10, 10, 4, 4).summary;

  assert.deepEqual(failures({ "core/domain/money.py": { summary: linesOnly } }), [
    "domena: gałęzie: brak danych w raporcie",
    "pieniądze: gałęzie: brak danych w raporcie",
  ]);
});

test("the script checks the report also when it is started through a link", () => {
  const folder = mkdtempSync(join(tmpdir(), "progi-"));
  const link = join(folder, "scripts");
  symlinkSync(dirname(dirname(fileURLToPath(import.meta.url))), link, "junction");
  try {
    const input = JSON.stringify({ files: { "core/domain/money.py": file(10, 10, 4, 3) } });
    const result = spawnSync(process.execPath, [join(link, "progi-pokrycia.mjs")], { input, encoding: "utf8" });

    assert.equal(result.status, 1, result.stderr);
    assert.match(result.stderr, /pieniądze: gałęzie 75\.0%/);
  } finally {
    // why: the link goes first, so that cleaning never reaches the real folder.
    unlinkSync(link);
    rmSync(folder, { recursive: true });
  }
});
