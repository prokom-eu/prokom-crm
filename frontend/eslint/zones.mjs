/**
 * Kto po co może sięgać. Reguła sprawdza miejsce docelowe, a nie zapis, więc ścieżka względna
 * i alias `@/` dają ten sam wynik.
 */
import { posix } from "node:path";

const CODE = "{js,jsx,mjs,cjs,ts,tsx,mts,cts}";

const SOURCE = "src/";

function placeOf(file) {
  const path = file.replaceAll("\\", "/");
  const start = path.lastIndexOf(`/${SOURCE}`);
  return start >= 0 ? path.slice(start + 1) : path;
}

/** Miejsce w `src/` albo `null`, gdy to biblioteka. */
function targetOf(source, file) {
  const isAlias = source.startsWith("@/");
  if (!isAlias && !source.startsWith(".")) return null;
  const path = isAlias ? SOURCE + source.slice(2) : `${posix.dirname(placeOf(file))}/${source}`;
  return posix
    .normalize(path)
    .replace(/\.[cm]?[jt]sx?$/, "")
    .replace(/\/(index)?$/, "");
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
      if (!node.source) return;
      // Adres składany w trakcie działania mógłby prowadzić wszędzie.
      if (typeof node.source.value !== "string") {
        context.report({ node, message });
        return;
      }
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
  files: [`src/app/(strefa)/**/*.${CODE}`, `src/features/strefa/**/*.${CODE}`],
  plugins,
  rules: {
    "zones/only-from": [
      "error",
      {
        allowed: [
          "^src/shared/(?!api/server$)",
          "^src/features/strefa/",
          "^src/app/\\(strefa\\)/",
          "^src/app/globals\\.css$",
        ],
        message: "Strefa klientów nie importuje panelu. Wspólną część przenieś do src/shared.",
      },
    ],
  },
};

/** Inaczej Strefa dostałaby panel okrężną drogą. */
/** @type {import("eslint").Linter.Config} */
export const sharedZone = {
  files: [`src/shared/**/*.${CODE}`],
  ignores: ["src/shared/**/__tests__/**"],
  plugins,
  rules: {
    "zones/only-from": [
      "error",
      { allowed: ["^src/shared/"], message: "src/shared nie zna funkcji ani stron." },
    ],
  },
};

/**
 * Układ panelu decyduje tylko, który ekran pokazać, i da się go pominąć w żądaniu. Strona, która
 * sama czyta dane na serwerze, mogłaby je wtedy oddać (docs/05-rdzen.md §1).
 */
/** @type {import("eslint").Linter.Config} */
export const panelPages = {
  files: [`src/app/(zespol)/(panel)/**/page.${CODE}`],
  plugins,
  rules: {
    "zones/only-from": [
      "error",
      {
        // Dane na serwerze czyta się przez `server.ts` w `src/shared/api` albo w funkcji.
        allowed: ["^(?!src/shared/api/server$|src/features/[^/]+/server$)"],
        message: "Strona panelu nie czyta danych na serwerze. Dane pobiera przeglądarka z API.",
      },
    ],
  },
};
