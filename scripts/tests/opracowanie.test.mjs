import assert from "node:assert/strict";
import { test } from "node:test";
import { SECTIONS, finishedItems, missingSections, parseStages, parseSteps, toHtml } from "../lib/opracowanie.mjs";

const PLAN = `
| Etap | Kroki |
|---|---|
| 0-A | 0.1 |
| 0-B | 0.2–0.3 |

### 0.1 Szkielet
- **Status:** zakończony (PR #4)
### 0.2 Typy
- **Status:** zakończony (PR #5)
### 0.3 Konta
- **Status:** w toku
### 0.8–0.10 Próby
- **Status każdej:** czeka na Krystiana
`;

test("steps are read with their status, ranges expanded", () => {
  const steps = parseSteps(PLAN);
  assert.deepEqual([...steps.keys()], ["0.1", "0.2", "0.3", "0.8", "0.9", "0.10"]);
  assert.equal(steps.get("0.1"), true);
  assert.equal(steps.get("0.3"), false);
});

test("a stage is finished only when all its steps are", () => {
  assert.deepEqual(parseStages(PLAN).get("0-B"), ["0.2", "0.3"]);
  assert.deepEqual(finishedItems(PLAN, ["fala-0-odbior.md", "fala-1a-pierwsza-czesc.md", "README.md"]), [
    "krok-0.1", "krok-0.2", "etap-0-A", "fala-0",
  ]);
});

test("missing sections are named", () => {
  const complete = SECTIONS.map((s) => `## ${s}\n\ntext`).join("\n\n");
  assert.deepEqual(missingSections(complete), []);
  assert.deepEqual(missingSections(complete.replace(`## ${SECTIONS[2]}`, "## Inne")), [SECTIONS[2]]);
  assert.deepEqual(missingSections(`\`\`\`\n## ${SECTIONS[0]}\n\`\`\``).includes(SECTIONS[0]), true);
});

test("bold text may contain code, and code may contain asterisks", () => {
  assert.equal(toHtml("**check `make`**, `a ** b ** c`"), "<p><strong>check <code>make</code></strong>, <code>a ** b ** c</code></p>");
});

test("markdown becomes html, and html in the text stays text", () => {
  const html = toHtml("# T\n\nA **b** `x<y>` <script>\n\n- one\n  - two\n- three\n\n1. a\n\n| a | b |\n|---|---|\n| `c|d` | 2 |\n\n```python\n# not a heading **raw**\n```");
  assert.match(html, /<h1>T<\/h1>/);
  assert.match(html, /<strong>b<\/strong> <code>x&lt;y&gt;<\/code> &lt;script&gt;/);
  assert.match(html, /<ul><li>one<ul><li>two<\/li><\/ul><\/li><li>three<\/li><\/ul>/);
  assert.match(html, /<ol><li>a<\/li><\/ol>/);
  assert.match(html, /<td><code>c\|d<\/code><\/td><td>2<\/td>/);
  assert.match(html, /<pre><code># not a heading \*\*raw\*\*\n<\/code><\/pre>/);
});
