/** Zapisy koloru wspólne dla reguły lint i testu arkuszy CSS. */
export const COLOR_VALUE =
  /#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/i;

// why: pełna lista CSS ma 148 nazw; to te, które ktoś naprawdę wpisze z głowy.
const NAMES =
  "black|white|silver|gr[ae]y|maroon|red|purple|fuchsia|magenta|green|lime|olive|yellow|navy|blue|teal|aqua|cyan|orange|gold|pink|brown|crimson|tomato|coral|salmon|indigo|violet|turquoise|beige|ivory";
export const COLOR_NAME = new RegExp(
  `(?<![\\w-])(?:light|dark|deep|medium|pale|hot)?(?:${NAMES})(?![\\w-])`,
  "i",
);
