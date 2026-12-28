import { expect, it } from "vitest";
import { money } from "./api";
import examples from "./examples.json";
it("formats INR in Indian notation", () =>
  expect(money(150000)).toBe("₹1,50,000"));
it("distinguishes open prices from zero", () => {
  expect(money(null)).toBe("To assess");
  expect(money(0)).toBe("₹0");
});
it("keeps ten distinct demonstration inputs", () =>
  expect(new Set(examples).size).toBe(10));

import { api } from "./api";
import { vi, afterEach } from "vitest";
afterEach(() => vi.unstubAllGlobals());
it("exposes provider retry time to the composer", async () => {
  vi.stubGlobal("localStorage", { getItem: () => null });
  vi.stubGlobal("fetch", async () =>
    Response.json(
      { detail: "Busy" },
      { status: 429, headers: { "Retry-After": "17" } },
    ),
  );
  await expect(api("/chat", { text: "Test" })).rejects.toMatchObject({
    message: "Busy",
    seconds: 17,
    status: 429,
  });
});
it("preserves the revision and request identifier in chat posts", async () => {
  vi.stubGlobal("localStorage", { getItem: () => null });
  const payload = {
    text: "Proceed",
    request_id: "client-request",
    revision: 4,
  };
  vi.stubGlobal("fetch", async (_: string, init: RequestInit) =>
    Response.json(JSON.parse(String(init.body))),
  );
  expect(await api("/chat", payload)).toEqual(payload);
});
