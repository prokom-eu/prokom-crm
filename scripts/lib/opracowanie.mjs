// Czyste funkcje opracowań: odczyt planu, sprawdzenie rozdziałów i zamiana Markdown na HTML.

export const SECTIONS = [
  "Co powstało", "Jak to działa", "Najważniejszy kod", "Decyzje i powody", "Zmiany w bazie i API", "Zabezpieczenia",
  "Testy", "Problemy po drodze", "Dług", "Jak sprawdzić", "Pojęcia do nauki",
];

const ID = String.raw`\d+[A-Z]?\.\d+`;

function expand(text) {
  return [...text.matchAll(new RegExp(`(${ID})(?:\\s*[–-]\\s*(${ID}))?`, "g"))].flatMap(([, from, to]) => {
    if (!to) return [from];
    const [wave, first] = from.split(".");
    const last = Number(to.split(".")[1]);
    return Array.from({ length: last - Number(first) + 1 }, (_, i) => `${wave}.${Number(first) + i}`);
  });
}

/** Mapa: krok → czy zakończony. */
export function parseSteps(plan) {
  const steps = new Map();
  for (const section of plan.split(/^### /m).slice(1)) {
    const ids = expand(section.match(new RegExp(`^${ID}(?:\\s*[–-]\\s*${ID})?`))?.[0] ?? "");
    const done = /^- \*\*Status[^*]*\*\*\s*zakończony/m.test(section);
    for (const id of ids) steps.set(id, done);
  }
  return steps;
}

/** Mapa: etap → lista kroków, z tabeli „Etap | Kroki”. */
export function parseStages(plan) {
  const rows = plan.matchAll(/^\|\s*(\d+[A-Z]?-[A-Z0-9]+)\s*\|\s*([^|]+)\|/gm);
  return new Map([...rows].map(([, id, steps]) => [id, expand(steps)]));
}

/** Co jest skończone i powinno mieć opracowanie. Fala liczy się od raportu odbioru. */
export function finishedItems(plan, receipts) {
  const steps = parseSteps(plan);
  const done = [...steps].filter(([, finished]) => finished).map(([id]) => `krok-${id}`);
  const stages = [...parseStages(plan)].filter(([, ids]) => ids.length && ids.every((id) => steps.get(id)));
  const waves = receipts.map((name) => name.match(/^fala-(.+)-odbior\.md$/)?.[1]).filter(Boolean);
  return [...done, ...stages.map(([id]) => `etap-${id}`), ...waves.map((id) => `fala-${id}`)];
}

export function missingSections(markdown) {
  const text = markdown.replace(/^```[\s\S]*?^```/gm, "");
  return SECTIONS.filter((name) => !new RegExp(`^## (?:\\d+\\. )?${name}`, "m").test(text));
}

const escapeHtml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** Wycina kod w linii, przekształca resztę i wkłada kod z powrotem. */
function aroundCode(text, transform, restore) {
  const codes = [];
  const safe = text.replace(/`[^`]+`/g, (code) => `\u0000${codes.push(code) - 1}\u0000`);
  return [transform(safe)].flat().map((part) => part.replace(/\u0000(\d+)\u0000/g, (_, i) => restore(codes[i])));
}

const inline = (text) => aroundCode(text, (safe) => escapeHtml(safe)
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
  .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2">$1</a>'), (code) => `<code>${escapeHtml(code.slice(1, -1))}</code>`)[0];

const splitRow = (line) => aroundCode(line.trim().replace(/^\||\|$/g, ""), (safe) => safe.split("|"), (code) => code)
  .map((cell) => inline(cell.trim()));

function table(lines) {
  const [head, , ...rows] = lines.map(splitRow);
  const cells = (row, tag) => `<tr>${row.map((c) => `<${tag}>${c}</${tag}>`).join("")}</tr>`;
  return `<table><thead>${cells(head, "th")}</thead><tbody>${rows.map((r) => cells(r, "td")).join("")}</tbody></table>`;
}

const ITEM = /^(\s*)([-*]|\d+\.)\s+(.*)$/;

function list(lines) {
  const [, indent, marker] = lines[0].match(ITEM);
  const tag = /\d/.test(marker) ? "ol" : "ul";
  const items = [];
  for (const line of lines) {
    const match = line.match(ITEM);
    if (match && match[1].length <= indent.length) items.push({ text: match[3], nested: [] });
    else if (match || items.at(-1).nested.length) items.at(-1).nested.push(line);
    else items.at(-1).text += ` ${line.trim()}`;
  }
  return `<${tag}>${items.map((i) => `<li>${inline(i.text)}${i.nested.length ? list(i.nested) : ""}</li>`).join("")}</${tag}>`;
}

/** Podzbiór Markdown używany w opracowaniach. HTML w tekście zawsze zostaje tekstem. */
export function toHtml(markdown) {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const out = [];
  const take = (test) => {
    const taken = [];
    while (lines.length && test(lines[0])) taken.push(lines.shift());
    return taken;
  };
  while (lines.length) {
    const line = lines[0];
    if (!line.trim()) lines.shift();
    else if (line.startsWith("```")) {
      lines.shift();
      out.push(`<pre><code>${take((l) => !l.startsWith("```")).map((l) => `${escapeHtml(l)}\n`).join("")}</code></pre>`);
      lines.shift();
    } else if (/^#{1,6} /.test(line)) {
      const [, marks, text] = lines.shift().match(/^(#+) (.*)$/);
      out.push(`<h${marks.length}>${inline(text)}</h${marks.length}>`);
    } else if (line.startsWith("|")) out.push(table(take((l) => l.startsWith("|"))));
    else if (ITEM.test(line)) out.push(list(take((l) => l.trim() && (ITEM.test(l) || /^\s/.test(l)))));
    else if (line.startsWith(">")) out.push(`<blockquote>${inline(take((l) => l.startsWith(">")).map((l) => l.replace(/^>\s?/, "")).join(" "))}</blockquote>`);
    else out.push(`<p>${inline([lines.shift(), ...take((l) => l.trim() && !/^(```|#{1,6} |\||>)/.test(l) && !ITEM.test(l))].join(" "))}</p>`);
  }
  return out.join("\n");
}
