export const LOGIN = "/logowanie";
export const START = "/";
export const SESSION_ENDED = "koniec-sesji";

// Zmyślony adres, tylko do sprawdzenia, czy ścieżka zostaje na tej samej stronie.
const HERE = "http://panel.invalid";

export const isLoginPage = (path: string) => path === LOGIN;

export function loginAddress(from: string, { sessionEnded = false } = {}): string {
  const query = new URLSearchParams();
  if (safeReturn(from) !== START) query.set("powrot", from);
  if (sessionEnded) query.set("powod", SESSION_ENDED);
  return query.size > 0 ? `${LOGIN}?${query.toString()}` : LOGIN;
}

/** Adres powrotu przychodzi z linku, więc może go podstawić ktoś obcy. Wolno tylko w głąb panelu. */
export function safeReturn(wanted: string | undefined): string {
  if (!wanted?.startsWith("/") || !URL.canParse(wanted, HERE)) return START;
  const { origin, pathname, search } = new URL(wanted, HERE);
  const isElsewhere = origin !== HERE || pathname.startsWith("//");
  return !isElsewhere && isPage(pathname) ? pathname + search : START;
}

/** Pliki z API i samo logowanie to nie miejsca, do których się wraca, jakkolwiek zapisane. */
function isPage(pathname: string): boolean {
  try {
    const path = decodeURIComponent(pathname).toLowerCase();
    return !isLoginPage(path) && !/^\/api(\/|$)/.test(path);
  } catch {
    return false;
  }
}
