#!/usr/bin/env node
// Progi pokrycia domeny i pieniędzy, osobno dla linii i gałęzi (docs/11 §6).
//   uv run coverage json -q -o - | node ../scripts/progi-pokrycia.mjs
// why: `coverage report --fail-under` liczy jedno i drugie razem, więc wiele prostych linii
// zakrywało brak testu gałęzi, a to w gałęziach są reguły.
import { readFileSync, realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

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
    return MEASURES.flatMap((measure) => {
      if (!isMeasured(summaries, measure)) return [`${name}: ${measure.name}: brak danych w raporcie`];
      const value = percent(summaries, measure);
      return value < threshold ? [`${name}: ${measure.name} ${shown(value)}%, próg ${threshold}%`] : [];
    });
  });
}

const isMeasured = (summaries, { all, covered }) =>
  summaries.every((summary) => Number.isInteger(summary[all]) && Number.isInteger(summary[covered]));

function percent(summaries, { all, covered }) {
  const sum = (key) => summaries.reduce((total, summary) => total + summary[key], 0);
  return sum(all) ? (100 * sum(covered)) / sum(all) : 100;
}

// why: zaokrąglenie w górę pokazałoby „100.0%, próg 100%” przy jednej brakującej gałęzi.
const shown = (value) => (Math.floor(value * 10) / 10).toFixed(1);

// why: realpath, bo Node podaje tu adres prawdziwego pliku, a skrypt można uruchomić przez dowiązanie.
if (process.argv[1] && fileURLToPath(import.meta.url) === realpathSync(process.argv[1])) {
  const problems = failures(JSON.parse(readFileSync(0, "utf8")).files);
  for (const problem of problems) console.error(`Pokrycie za niskie. ${problem}`);
  if (!problems.length) console.log("Progi pokrycia domeny i pieniędzy: OK");
  process.exit(problems.length ? 1 : 0);
}
