#!/usr/bin/env node
// Składa całą dokumentację w jeden plik do czytania od deski do deski: node scripts/ksiega.mjs [plik-wyjściowy]
// Plik wynikowy jest generowany i nie trafia do repozytorium (.gitignore). Źródłem prawdy zostają pliki w docs/.
import { readFileSync, writeFileSync, readdirSync, existsSync } from "node:fs";
import { join } from "node:path";

const root = new URL("..", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const out = process.argv[2] || join(root, "ksiega-prokom-crm.md");
const read = (p) => readFileSync(join(root, p), "utf8").replace(/\r\n/g, "\n").trim();
const list = (dir, re) => (existsSync(join(root, dir)) ? readdirSync(join(root, dir)).filter((f) => re.test(f)).sort().map((f) => `${dir}/${f}`) : []);

const parts = [
  ["Część I. Start", ["START-TUTAJ.md", "README.md", "CLAUDE.md"]],
  ["Część II. Dokumentacja", list("docs", /^\d\d-.*\.md$/)],
  ["Część III. Decyzje (ADR)", list("docs/adr", /\.md$/)],
  ["Część IV. Analizy i dzienniki", [...list("prywatne", /^(analiza|dziennik)-.*\.md$/), "docs/ekrany/README.md"]],
  ["Część V. Zasady i polecenia Claude Code", [...list(".claude/rules", /\.md$/), ...list("prompty", /\.md$/)]],
  ["Część VI. Źródła z grudnia 2026", list("prywatne/zrodla", /\.md$/)],
];

// Nagłówki plików schodzą o jeden poziom, żeby tytuł pliku był rozdziałem części. Bloki kodu zostają nietknięte.
let fence = false;
function body(text) {
  fence = false;
  return text.split("\n").map((l) => {
    if (/^\s*(```|~~~)/.test(l)) { fence = !fence; return l; }
    return !fence && /^#{1,5} /.test(l) ? `#${l}` : l;
  }).join("\n");
}

const toc = [];
let doc = "";
let files = 0;
for (const [title, paths] of parts) {
  const present = paths.filter((p) => existsSync(join(root, p)));
  if (!present.length) continue;
  doc += `\n\n# ${title}\n`;
  toc.push(`- **${title}**`);
  for (const p of present) {
    files += 1;
    toc.push(`  - \`${p}\``);
    doc += `\n\n<!-- plik: ${p} -->\n\n${body(read(p))}\n`;
  }
}
const head = `# PRO-KOM System: księga projektu\n\nJeden plik złożony z ${files} plików repozytorium. Do czytania i do przekazania modelowi w całości. `
  + `Źródłem prawdy zostają pliki w \`docs/\`: zmiany rób tam, a księgę złóż ponownie poleceniem \`make ksiega\`.\n\n## Spis plików\n\n${toc.join("\n")}\n`;
writeFileSync(out, head + doc + "\n", "utf8");
console.log(`księga: ${out} (${files} plików, ${Math.round((head.length + doc.length) / 1024)} KB)`);
