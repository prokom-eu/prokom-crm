// Wygląd tylko z tokenów (docs/17-wyglad.md §2): bez koloru, promienia i kroju wpisanego ręcznie.
const COLOR =
  /#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/i;
const PALETTE =
  /(?:^|[\s:!])(?:bg|text|border|outline|ring|fill|stroke|shadow|from|via|to|accent|caret|decoration|divide|placeholder)-(?:white|black|(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d+)/;
const RADIUS =
  /(?:^|[\s:!])rounded(?:-(?:[trblse]|[trbl][lr]|[se][se]))?(?:-(?:\[|\(|none|xs|sm|md|lg|xl|[234]xl|full))?(?=[\s\d[(]|$)/;
const FONT = /(?:^|[\s:!])font-(?:\[|\(|sans|serif|mono)/;

const STYLE_KEYS =
  /^(?:color|fill|stroke|background|fontFamily|font|borderRadius|.*Color|border.*Radius)$/;
const SVG_COLORS = new Set(["fill", "stroke", "color", "stopColor"]);
const ALLOWED = /^(?:none|inherit|transparent|currentColor|var\(--[\w-]+\))$/;

const isTooLiteral = (value) =>
  typeof value === "number" || (typeof value === "string" && !ALLOWED.test(value));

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
      if (reported.has(node)) return;
      reported.add(node);
      context.report({ node, messageId: "raw", data: { value: String(value).trim() } });
    };
    const checkText = (node, text, isLinkTarget) => {
      for (const pattern of [COLOR, PALETTE, RADIUS, FONT]) {
        const found = pattern.exec(text);
        if (found && !(isLinkTarget && pattern === COLOR)) return report(node, found[0]);
      }
    };
    return {
      "Property[key.name] > Literal.value"(node) {
        if (STYLE_KEYS.test(node.parent.key.name) && isInStyle(node) && isTooLiteral(node.value))
          report(node, node.value);
      },
      "JSXAttribute > Literal"(node) {
        if (SVG_COLORS.has(node.parent.name.name) && isTooLiteral(node.value))
          report(node, node.value);
      },
      "Literal:exit"(node) {
        if (typeof node.value !== "string") return;
        checkText(
          node,
          node.value,
          node.parent.type === "JSXAttribute" && node.parent.name.name === "href",
        );
      },
      TemplateElement(node) {
        checkText(node, node.value.raw, false);
      },
    };
  },
};

function isInStyle(node) {
  for (let parent = node.parent; parent; parent = parent.parent)
    if (parent.type === "JSXAttribute") return parent.name.name === "style";
  return false;
}

export default rule;
