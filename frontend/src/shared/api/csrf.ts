import type { Middleware } from "openapi-fetch";

// Nazwy z ustawień Django: na serwerze firmy z przedrostkiem, lokalnie bez (docs/05 §1).
const COOKIES = ["__Host-csrftoken", "csrftoken"];
const READING = new Set(["GET", "HEAD", "OPTIONS"]);

function csrfToken(): string | undefined {
  const cookies = new Map(
    document.cookie.split("; ").map((cookie) => {
      const [name = "", ...value] = cookie.split("=");
      return [name, value.join("=")];
    }),
  );
  return COOKIES.map((name) => cookies.get(name)).find(Boolean);
}

export const csrf: Middleware = {
  onRequest({ request }) {
    if (READING.has(request.method)) return;
    // why: czytany za każdym razem, bo logowanie zmienia token.
    const token = csrfToken();
    if (token) request.headers.set("X-CSRFToken", token);
  },
};
