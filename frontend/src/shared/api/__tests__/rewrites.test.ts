import { describe, expect, it } from "vitest";

import packageJson from "../../../../package.json";
import { apiRewrites } from "../rewrites";

describe("apiRewrites", () => {
  it("leaves /api to Nginx in a production build", () => {
    expect(apiRewrites({ development: false, apiOrigin: undefined })).toEqual([]);
  });

  it("forwards to the local API in development", () => {
    expect(apiRewrites({ development: true, apiOrigin: undefined })).toEqual([
      { source: "/api/:path*", destination: "http://127.0.0.1:8000/api/:path*" },
    ]);
  });

  it("forwards to the given API in browser tests", () => {
    const [rule] = apiRewrites({ development: false, apiOrigin: "http://127.0.0.1:9100" });

    expect(rule?.destination).toBe("http://127.0.0.1:9100/api/:path*");
  });
});

describe("pnpm dev", () => {
  it("is not reachable from the local network, because it forwards to an API in debug mode", () => {
    expect(packageJson.scripts.dev).toContain("-H 127.0.0.1");
  });
});
