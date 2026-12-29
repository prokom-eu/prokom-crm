/**
 * Kto po co może sięgać. Reguła sprawdza miejsce docelowe, a nie zapis, więc ścieżka względna
 * i alias `@/` dają ten sam wynik.
 */
import { posix } from "node:path";

const SOURCE = "src/";

function placeOf(file) {
  const path = file.replaceAll("\\", "/");
  const start = path.lastIndexOf(`/${SOURCE}`);
  return start >= 0 ? path.slice(start + 1) : path;
}

/** Miejsce w `src/` albo `null`, gdy to biblioteka. */
function targetOf(source, file) {
  if (source.startsWith("@/")) return SOURCE + source.slice(2);
  if (source.startsWith(".")) return posix.join(posix.dirname(placeOf(file)), source);
  return null;
}

/** @type {import("eslint").Rule.RuleModule} */
const onlyFrom = {
  meta: {
    type: "problem",
    schema: [
      {
        type: "object",
        properties: {
          allowed: { type: "array", items: { type: "string" } },
          message: { type: "string" },
        },
        required: ["allowed", "message"],
        additionalProperties: false,
      },
    ],
  },
  create(context) {
    const [{ allowed, message }] = context.options;
    const patterns = allowed.map((pattern) => new RegExp(pattern));
    const check = (node) => {
      if (typeof node.source?.value !== "string") return;
      const target = targetOf(node.source.value, context.filename);
      if (target === null || patterns.some((pattern) => pattern.test(target))) return;
      context.report({ node, message });
    };
    return {
      ImportDeclaration: check,
      ImportExpression: check,
      ExportNamedDeclaration: check,
      ExportAllDeclaration: check,
    };
  },
};

const plugins = { zones: { rules: { "only-from": onlyFrom } } };

/** Strefa klientów nie zna panelu ani serwerowych pytań w imieniu pracownika (docs/18-strefy.md). */
/** @type {import("eslint").Linter.Config} */
export const portalZone = {
  files: ["src/app/(strefa)/**/*.{ts,tsx}", "src/features/strefa/**/*.{ts,tsx}"],
  plugins,
  rules: {
    "zones/only-from": [
      "error",
      {
        allowed: [
          "^src/shared/(?!api/server$)",
          "^src/features/strefa/",
          "^src/app/\\(strefa\\)/",
          "^src/app/(font|globals\\.css)$",
        ],
        message: "Strefa klientów nie importuje panelu. Wspólną część przenieś do src/shared.",
      },
    ],
  },
};

/** Inaczej Strefa dostałaby panel okrężną drogą. */
/** @type {import("eslint").Linter.Config} */
export const sharedZone = {
  files: ["src/shared/**/*.{ts,tsx}"],
  ignores: ["src/shared/**/__tests__/**"],
  plugins,
  rules: {
    "zones/only-from": [
      "error",
      { allowed: ["^src/shared/"], message: "src/shared nie zna funkcji ani stron." },
    ],
  },
};
