import { execFileSync } from "node:child_process";
import { dirname, resolve } from "node:path";

export const git = (args, options = {}) =>
  execFileSync("git", args, { encoding: "utf8", maxBuffer: 256 * 1024 * 1024, ...options });

// why: prywatne/ is ignored by Git, so it exists only in the main checkout, never in a worktree.
export const mainCheckout = () => dirname(resolve(git(["rev-parse", "--git-common-dir"]).trim()));
