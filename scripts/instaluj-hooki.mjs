#!/usr/bin/env node
// Instaluje hooki Gita z blokadą prywatne/ (make setup). Kopia leży w katalogu Gita, a nie w plikach
// gałęzi: Git po cichu pomija brakujący katalog hooków, więc na starszej gałęzi blokady by nie było.
import { copyFileSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { git } from "./lib/repo.mjs";

const scripts = dirname(fileURLToPath(import.meta.url));
const target = join(resolve(git(["rev-parse", "--git-common-dir"]).trim()), "hooki-prokom");

mkdirSync(join(target, "lib"), { recursive: true });
for (const file of ["blokada-prywatne.mjs", "lib/repo.mjs"]) copyFileSync(join(scripts, file), join(target, file));
for (const hook of ["pre-commit", "pre-push"]) {
  writeFileSync(join(target, hook), `#!/bin/sh\nexec node "$(dirname "$0")/blokada-prywatne.mjs" ${hook} "$1"\n`, { mode: 0o755 });
}
git(["config", "core.hooksPath", target.replaceAll("\\", "/")]);
