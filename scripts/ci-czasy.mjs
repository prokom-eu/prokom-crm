#!/usr/bin/env node
// Mierzy, ile naprawdę trwa CI i scalanie. Liczby zamiast wrażeń.
//   node scripts/ci-czasy.mjs [--since RRRR-MM-DD] [--repo właściciel/nazwa]
// Cele z docs/13-ci-cd-i-pr.md: mediana PR do 5 min, p90 do 8 min, co najmniej 85% PR zielonych za pierwszym razem.
import { execFileSync } from "node:child_process";

const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const repo = opt("--repo") ?? "{owner}/{repo}";
const since = opt("--since") ?? new Date(Date.now() - 14 * 864e5).toISOString().slice(0, 10);
const api = (path) => JSON.parse(execFileSync("gh", ["api", path], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 }));
const min = (a, b) => (new Date(b) - new Date(a)) / 60000;
const q = (xs, p) => { if (!xs.length) return NaN; const s = [...xs].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; };
const f = (x) => (Number.isNaN(x) ? "  -  " : x.toFixed(1).padStart(5));

const runs = [];
for (let page = 1; page <= 10; page++) {
  const d = api(`repos/${repo}/actions/runs?per_page=100&page=${page}&created=>=${since}`);
  runs.push(...d.workflow_runs);
  if (d.workflow_runs.length < 100) break;
}
const done = runs.filter((r) => r.status === "completed" && r.run_started_at && r.event !== "dynamic");
console.log(`Repozytorium ${repo === "{owner}/{repo}" ? "bieżące" : repo}, biegi od ${since}: ${done.length}\n`);
console.log("workflow / zdarzenie               n   mediana   p90    max   zielone  czerwone  przerwane");
const groups = new Map();
for (const r of done) { const k = `${r.name} / ${r.event}`; groups.set(k, [...(groups.get(k) ?? []), r]); }
for (const [k, rs] of [...groups].sort((a, b) => b[1].length - a[1].length)) {
  const d = rs.map((r) => min(r.run_started_at, r.updated_at));
  const c = (x) => rs.filter((r) => r.conclusion === x).length;
  console.log(`${k.slice(0, 30).padEnd(30)} ${String(rs.length).padStart(4)}   ${f(q(d, 0.5))}  ${f(q(d, 0.9))}  ${f(Math.max(...d))}   ${String(c("success")).padStart(5)}  ${String(c("failure")).padStart(7)}  ${String(c("cancelled")).padStart(8)}`);
}

// Czy PR był zielony za pierwszym razem: pierwszy zakończony bieg CI na gałęzi.
const first = new Map();
for (const r of [...done].reverse()) if (r.event === "pull_request" && r.name === "CI" && r.conclusion !== "cancelled" && !first.has(r.head_branch)) first.set(r.head_branch, r.conclusion);
const green = [...first.values()].filter((c) => c === "success").length;
if (first.size) console.log(`\nPR zielone za pierwszym razem: ${green} z ${first.size} (${Math.round((100 * green) / first.size)}%)`);

const mainRed = done.filter((r) => r.head_branch === "main" && r.event === "push" && r.conclusion === "failure").length;
console.log(`Czerwone biegi na main: ${mainRed}`);

const prs = api(`repos/${repo}/pulls?state=closed&per_page=100`).filter((p) => p.merged_at && p.merged_at >= since);
const t = prs.map((p) => min(p.created_at, p.merged_at));
if (t.length) console.log(`Scalone PR: ${t.length}. Od otwarcia do scalenia: mediana ${f(q(t, 0.5)).trim()} min, p90 ${f(q(t, 0.9)).trim()} min.`);
