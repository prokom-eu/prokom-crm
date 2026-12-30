import type { Page } from "@playwright/test";

/** Numery, daty i kwoty złamane w środku: takiej liczby nie da się przeczytać jednym rzutem oka. */
export function brokenNumbers(page: Page) {
  return page.evaluate(() => {
    const found: string[] = [];
    const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = texts.nextNode(); node; node = texts.nextNode()) {
      for (const match of (node.textContent ?? "").matchAll(/[\d/.,\u00a0]{5,}(zł)?/g)) {
        const range = document.createRange();
        range.setStart(node, match.index);
        range.setEnd(node, match.index + match[0].length);
        const lines = new Set([...range.getClientRects()].map((box) => Math.round(box.top)));
        if (lines.size > 1) found.push(match[0]);
      }
    }
    return found;
  });
}

/** Elementy, których treść wychodzi poza kartę albo kartę wypycha za ekran. */
export function overflowing(page: Page) {
  return page.evaluate(() => {
    const tolerance = 1;
    const found: string[] = [];
    for (const card of document.querySelectorAll("main section")) {
      const edge = card.getBoundingClientRect();
      if (edge.right > window.innerWidth + tolerance) found.push(`karta: ${card.textContent}`);
      for (const element of card.querySelectorAll("*")) {
        const box = element.getBoundingClientRect();
        const isHidden =
          box.width <= 1 ||
          element.closest(".sr-only") !== null ||
          // Pole, które biblioteka dokłada formularzowi. Nikt go nie widzi.
          element.matches('input[aria-hidden="true"]');
        const isOutside = box.right > edge.right + tolerance || box.left < edge.left - tolerance;
        const isCut =
          element.scrollWidth > element.clientWidth + tolerance &&
          getComputedStyle(element).display !== "inline" &&
          element.tagName !== "INPUT";
        if (!isHidden && (isOutside || isCut)) found.push(element.outerHTML.slice(0, 160));
      }
    }
    if (document.documentElement.scrollWidth > window.innerWidth) found.push("cała strona");
    return found;
  });
}
