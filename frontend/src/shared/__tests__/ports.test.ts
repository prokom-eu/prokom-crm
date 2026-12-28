import { describe, expect, it } from "vitest";

import { worktreePorts } from "../../../e2e/ports";

describe("porty testów w przeglądarce i zrzutów", () => {
  it("są inne w każdym worktree, więc dwie sesje biegną naraz", () => {
    const one = Object.values(worktreePorts("D:/prokom-crm/frontend"));
    const other = Object.values(worktreePorts("D:/prokom-crm/.claude/worktrees/oferty/frontend"));

    expect(new Set([...one, ...other]).size).toBe(one.length + other.length);
  });

  it("nie zmieniają się między uruchomieniami i mieszczą się w dozwolonym zakresie", () => {
    const ports = worktreePorts("D:/prokom-crm/frontend");

    expect(worktreePorts("D:/prokom-crm/frontend")).toEqual(ports);
    expect(Math.min(...Object.values(ports))).toBeGreaterThan(1024);
    expect(Math.max(...Object.values(ports))).toBeLessThan(49_152);
  });
});
