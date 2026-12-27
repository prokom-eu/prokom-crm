#!/usr/bin/env node
// Progi pokrycia domeny i pieniędzy, osobno dla linii i gałęzi (docs/11 §6).
//   uv run coverage json -q -o - | node ../scripts/progi-pokrycia.mjs
// why: `coverage report --fail-under` liczy jedno i drugie razem, więc wiele prostych linii
// zakrywało brak testu gałęzi, a to w gałęziach są reguły.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const GROUPS = [
  { name: "domena", files: /^(core|apps\/[^/]+)\/domain\//, threshold: 95 },
  { name: "pieniądze", files: /^(core\/domain\/money|apps\/offers\/domain\/pricing)\.py$/, threshold: 100 },
];
const MEASURES = [
  { name: "linie", all: "num_statements", covered: "covered_lines" },
  { name: "gałęzie", all: "num_branches", covered: "covered_branches" },
];

export function failures(files) {
  return GROUPS.flatMap(({ name, files: pattern, threshold }) => {
    const summaries = Object.entries(files).filter(([path]) => pattern.test(path.replaceAll("\\", "/"))).map(([, file]) => file.summary);
    if (!summaries.length) return [`${name}: brak plików w raporcie`];
    return MEASURES.map((measure) => ({ ...measure, percent: percent(summaries, measure) }))
      .filter((measure) => measure.percent < threshold)
      .map((measure) => `${name}: ${measure.name} ${shown(measure.percent)}%, próg ${threshold}%`);
  });
}

function percent(summaries, { all, covered }) {
  const sum = (key) => summaries.reduce((total, summary) => total + summary[key], 0);
  return sum(all) ? (100 * sum(covered)) / sum(all) : 100;
}

// why: zaokrąglenie w górę pokazałoby „100.0%, próg 100%” przy jednej brakującej gałęzi.
const shown = (value) => (Math.floor(value * 10) / 10).toFixed(1);

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const problems = failures(JSON.parse(readFileSync(0, "utf8")).files);
  for (const problem of problems) console.error(`Pokrycie za niskie. ${problem}`);
  if (!problems.length) console.log("Progi pokrycia domeny i pieniędzy: OK");
  process.exit(problems.length ? 1 : 0);
}
