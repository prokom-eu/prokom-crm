// Hook PostToolUse dla Edit/Write: formatuje plik, który Claude właśnie zmienił.
// Wejście: JSON na stdin (tool_input.file_path, cwd).
// why: w worktree zmienna CLAUDE_PROJECT_DIR wskazuje katalog startowy sesji, a nie worktree,
// dlatego korzeń repozytorium bierzemy z położenia samego pliku.
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, extname, relative, sep } from "node:path";

let raw = "";
process.stdin.on("data", (d) => (raw += d));
process.stdin.on("end", () => {
  let file = "";
  try {
    file = JSON.parse(raw).tool_input?.file_path ?? "";
  } catch {
    process.exit(0);
  }
  if (!file || !existsSync(file)) process.exit(0);

  let root = "";
  try {
    root = execFileSync("git", ["-C", dirname(file), "rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
  } catch {
    process.exit(0);
  }
  const rel = relative(root, file).split(sep).join("/");
  const ext = extname(file);
  const run = (cwd, cmd, args) => {
    try {
      execFileSync(cmd, args, { cwd, stdio: "ignore", shell: process.platform === "win32" });
    } catch {
      // why: formatowanie jest pomocą, nie bramką. Błędy stylu i tak zatrzyma `make check`.
    }
  };

  if (rel.startsWith("backend/") && ext === ".py") {
    run(`${root}/backend`, "uv", ["run", "ruff", "format", "--quiet", file]);
    run(`${root}/backend`, "uv", ["run", "ruff", "check", "--fix", "--quiet", file]);
  } else if ((rel.startsWith("agent/") || rel.startsWith("asystent/")) && ext === ".py") {
    const dir = rel.split("/")[0];
    run(`${root}/${dir}`, "uv", ["run", "ruff", "format", "--quiet", file]);
  } else if (rel.startsWith("frontend/") && [".ts", ".tsx", ".js", ".jsx", ".mjs", ".json", ".css"].includes(ext)) {
    run(`${root}/frontend`, "pnpm", ["exec", "prettier", "--write", "--log-level", "warn", file]);
  }
  process.exit(0);
});
