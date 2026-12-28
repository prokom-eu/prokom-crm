// Wygląd tylko z tokenów (docs/17-wyglad.md §2): bez koloru, promienia i kroju wpisanego ręcznie.
import { COLOR_NAME, COLOR_VALUE } from "./colors.mjs";

// Klasy Tailwinda, także w zmiennych, więc szukamy ich w każdym tekście.
const PALETTE =
  /(?:^|[\s:!])(?:bg|text|border|outline|ring|fill|stroke|shadow|from|via|to|accent|caret|decoration|divide|placeholder)-(?:white|black|(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d+)/;
const RADIUS =
  /(?:^|[\s:!])rounded(?:-(?:[trblse]|[trbl][lr]|[se][se]))?(?:-(?:\[|\(|none|xs|sm|md|lg|xl|[234]xl|full))?(?=[\s\d[(]|$)/;
const FONT = /(?:^|[\s:!])font-(?:\[|\(|sans|serif|mono)/;
const PROPERTY_IN_CLASS =
  /\[(?:color|background|[\w-]+-color|fill|stroke|font|font-family|[\w-]*radius):/;
const NAME_IN_CLASS = new RegExp(`-\\[${COLOR_NAME.source}\\]`, "i");
// „Sprawa #1024” to numer. Kolor z samych cyfr stoi w nawiasie klasy albo jest całym tekstem.
const NUMBER_IN_TEXT = /(?<!^|\[)#\d+\b|^#\d{1,5}$/g;

// Właściwości, których wartością może być tylko token, i takie, które token mają w środku.
const TOKEN_ONLY = /^(?:color|fill|stroke|font|fontFamily|.*Color|.*[rR]adius)$/;
const WITH_COLOR = /^(?:background|border.*|outline|.*[sS]hadow|filter|backdropFilter)$/;
const UNAMBIGUOUS =
  /^(?:fontFamily|(?:background|border\w*|outline|accent|caret)Color|border\w*Radius)$/;
const SVG_COLORS = /^(?:fill|stroke|color|stopColor|floodColor)$/;
const ALLOWED = /^(?:none|inherit|transparent|currentColor|var\(--[\w-]+\))$/;

const isColorName = (value) => new RegExp(`^${COLOR_NAME.source}$`, "i").test(value);

/** Wszystkie wartości, które wyrażenie może dać: gałęzie warunku, wartość zapasowa, szablon. */
function possibleValues(node) {
  switch (node?.type) {
    case "Literal":
      return [{ node, value: node.value }];
    case "TemplateLiteral":
      return [{ node, value: node.quasis.map((part) => part.value.cooked).join("x") }];
    case "ConditionalExpression":
      return [...possibleValues(node.consequent), ...possibleValues(node.alternate)];
    case "LogicalExpression":
      return [...possibleValues(node.left), ...possibleValues(node.right)];
    case "JSXExpressionContainer":
    case "TSAsExpression":
    case "TSSatisfiesExpression":
      return possibleValues(node.expression);
    default:
      return [];
  }
}

function isRawIn(name, value, isStyle) {
  if (typeof value === "number")
    return TOKEN_ONLY.test(name) && (isStyle || UNAMBIGUOUS.test(name));
  if (typeof value !== "string" || ALLOWED.test(value)) return false;
  if (WITH_COLOR.test(name) && !TOKEN_ONLY.test(name))
    return COLOR_NAME.test(value.replaceAll(/var\([^)]*\)/g, ""));
  if (!TOKEN_ONLY.test(name)) return false;
  // why: poza stylem `color` bywa zwykłym polem danych, np. „Kolor obudowy”.
  return isStyle || UNAMBIGUOUS.test(name) || isColorName(value);
}

function rawInText(text, isLinkTarget) {
  if (!isLinkTarget) {
    const color = COLOR_VALUE.exec(text.replaceAll(NUMBER_IN_TEXT, ""));
    if (color) return color[0];
  }
  for (const pattern of [PALETTE, RADIUS, FONT, PROPERTY_IN_CLASS, NAME_IN_CLASS]) {
    const found = pattern.exec(text);
    if (found) return found[0];
  }
  return undefined;
}

function isInStyle(node) {
  for (let parent = node.parent; parent; parent = parent.parent)
    if (parent.type === "JSXAttribute") return parent.name.name === "style";
  return false;
}

/** @type {import("eslint").Rule.RuleModule} */
const rule = {
  meta: {
    type: "problem",
    messages: {
      raw: "Wpisane ręcznie: „{{ value }}”. Użyj tokenu z src/shared/ui/tokens.css.",
    },
    schema: [],
  },
  create(context) {
    const reported = new Set();
    const report = (node, value) => {
      const place = node.type === "TemplateElement" ? node.parent : node;
      if (reported.has(place)) return;
      reported.add(place);
      context.report({ node: place, messageId: "raw", data: { value: String(value).trim() } });
    };
    return {
      Property(node) {
        const name = String(node.key.name ?? node.key.value);
        const isStyle = isInStyle(node);
        for (const possible of possibleValues(node.value))
          if (isRawIn(name, possible.value, isStyle)) report(possible.node, possible.value);
      },
      JSXAttribute(node) {
        if (!SVG_COLORS.test(node.name.name)) return;
        for (const possible of possibleValues(node.value))
          if (isRawIn("fill", possible.value, true)) report(possible.node, possible.value);
      },
      "Literal:exit"(node) {
        if (typeof node.value !== "string") return;
        const isLink = node.parent.type === "JSXAttribute" && node.parent.name.name === "href";
        const raw = rawInText(node.value, isLink);
        if (raw) report(node, raw);
      },
      TemplateElement(node) {
        const raw = rawInText(node.value.raw, false);
        if (raw) report(node, raw);
      },
    };
  },
};

export default rule;
