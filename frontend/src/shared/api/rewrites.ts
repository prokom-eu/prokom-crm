export const LOCAL_API = "http://127.0.0.1:8000";

interface Options {
  development: boolean;
  apiOrigin: string | undefined;
}

/**
 * Next forwards /api to Django only in development and in browser tests. On the server Nginx does
 * it: a second way in would skip the limits set there.
 */
export function apiRewrites({ development, apiOrigin }: Options) {
  const origin = apiOrigin ?? (development ? LOCAL_API : undefined);
  return origin ? [{ source: "/api/:path*", destination: `${origin}/api/:path*` }] : [];
}
