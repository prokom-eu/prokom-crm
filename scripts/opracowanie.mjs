#!/usr/bin/env node
// Prywatne opracowania inżynierskie: prywatne/opracowania/<krok|etap|fala>-<id>.md → .pdf (skill /opracowanie).
//   node scripts/opracowanie.mjs --sciezka krok 0.3   ścieżka pliku Markdown do napisania
//   node scripts/opracowanie.mjs krok 0.3             sprawdza rozdziały i składa PDF
//   node scripts/opracowanie.mjs --brak               czego brakuje według docs/14 i docs/odbiory
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { finishedItems, missingSections, toHtml } from "./lib/opracowanie.mjs";
import { git, mainCheckout } from "./lib/repo.mjs";

const dir = join(mainCheckout(), "prywatne", "opracowania");

const fail = (message) => {
  console.error(`opracowanie: ${message}`);
  process.exit(1);
};

const CSS = `@page{size:A4;margin:18mm 16mm}body{font:10.5pt/1.5 "Segoe UI",system-ui,sans-serif;color:#1c1f24}
h1{font-size:20pt;line-height:1.2}h2{font-size:14pt;margin-top:22pt;border-bottom:1px solid #ccd2d9;padding-bottom:3pt}h3{font-size:11.5pt}
h1,h2,h3{break-after:avoid}pre{background:#f4f6f8;border:1px solid #dde2e7;border-radius:4px;padding:8pt;white-space:pre-wrap;overflow-wrap:anywhere;font-size:8.5pt;line-height:1.4}
code{font-family:"Cascadia Mono",Consolas,monospace;font-size:.92em;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;font-size:9.5pt}
th,td{border:1px solid #ccd2d9;padding:4pt 6pt;text-align:left;vertical-align:top}th{background:#eef1f4}tr{break-inside:avoid}
blockquote{margin:0;padding-left:10pt;border-left:3px solid #9aa5b1}`;

function browser() {
  const programs = [process.env.PROGRAMFILES, process.env["PROGRAMFILES(X86)"], process.env.LOCALAPPDATA].filter(Boolean);
  const names = ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"];
  const paths = [
    ...programs.flatMap((p) => names.map((n) => join(p, n))),
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ];
  return paths.find(existsSync) ?? null;
}

function print(source, target) {
  const title = readFileSync(source, "utf8").match(/^# (.+)$/m)?.[1] ?? "Opracowanie";
  // why: the policy blocks every network request, so nothing from a private document leaves the computer.
  const html = `<!doctype html><html lang="pl"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>${title.replace(/[<&]/g, "")}</title><style>${CSS}</style></head><body>${toHtml(readFileSync(source, "utf8"))}</body></html>`;
  const program = browser();
  if (!program) fail("nie znalazłem Chrome ani Edge, a to one składają PDF.");
  const work = mkdtempSync(join(tmpdir(), "opracowanie-"));
  const page = join(work, "page.html");
  const pdf = join(work, "page.pdf");
  try {
    writeFileSync(page, html);
    execFileSync(program, ["--headless=new", "--disable-gpu", "--no-first-run", `--user-data-dir=${join(work, "profile")}`,
      // why: the browser itself would talk to Google services on every run.
      "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND", "--no-pdf-header-footer", `--print-to-pdf=${pdf}`, pathToFileURL(page).href], { stdio: "ignore", timeout: 60_000 });
    // why: an exception, not process.exit, so that `finally` removes the private text from the temp directory.
    if (!existsSync(pdf)) throw new Error("przeglądarka nie utworzyła PDF.");
    writeFileSync(target, readFileSync(pdf));
  } finally {
    rmSync(work, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
  }
}

function itemName([kind, id] = []) {
  if (!["krok", "etap", "fala"].includes(kind) || !/^[0-9A-Za-z][0-9A-Za-z.-]*$/.test(id ?? "")) {
    fail("podaj rodzaj i numer, na przykład: krok 0.3, etap 0-B, fala 0.");
  }
  return `${kind}-${id}`;
}

function listMissing() {
  const root = git(["rev-parse", "--show-toplevel"]).trim();
  const receipts = join(root, "docs", "odbiory");
  const finished = finishedItems(readFileSync(join(root, "docs", "14-plan-realizacji.md"), "utf8"), existsSync(receipts) ? readdirSync(receipts) : []);
  const isCurrent = (name) => {
    const [md, pdf] = [".md", ".pdf"].map((ext) => join(dir, name + ext));
    return existsSync(pdf) && (!existsSync(md) || statSync(pdf).mtimeMs >= statSync(md).mtimeMs);
  };
  const missing = finished.filter((name) => !isCurrent(name));
  console.log(missing.length ? `Brakuje opracowań (${missing.length}):\n${missing.map((m) => `  /opracowanie ${m.replace("-", " ")}`).join("\n")}` : "Wszystkie zakończone kroki, etapy i fale mają opracowanie.");
}

const args = process.argv.slice(2);
if (args[0] === "--brak") listMissing();
else if (args[0] === "--sciezka") {
  mkdirSync(dir, { recursive: true });
  console.log(join(dir, `${itemName(args.slice(1))}.md`));
} else {
  const name = itemName(args);
  const source = join(dir, `${name}.md`);
  if (!existsSync(source)) fail(`nie ma pliku ${source}. Najpierw napisz go skillem /opracowanie.`);
  const missing = missingSections(readFileSync(source, "utf8"));
  if (missing.length) fail(`brakuje rozdziałów: ${missing.join(", ")}.`);
  const target = join(dir, `${name}.pdf`);
  try {
    print(source, target);
  } catch (error) {
    fail(error.message);
  }
  console.log(`opracowanie: ${target}`);
}
