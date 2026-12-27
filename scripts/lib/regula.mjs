// Którym poleceniem ustawić regułę gałęzi main na GitHubie.
const RULESETS = "repos/{owner}/{repo}/rulesets";

export const LIST_RULES = ["api", RULESETS, "--jq", '.[] | select(.name == "main" and .source_type == "Repository") | .id'];

// why: drugie POST założyłoby drugą regułę obok starej, więc istniejącą podmieniamy.
export function setRule(listed) {
  const ids = listed.split("\n").map((id) => id.trim()).filter(Boolean);
  if (ids.length > 1) throw new Error("jest kilka reguł main");
  const target = ids.length ? ["--method", "PUT", `${RULESETS}/${ids[0]}`] : ["--method", "POST", RULESETS];
  return ["api", ...target, "--input", "infra/github/ruleset-main.json"];
}
