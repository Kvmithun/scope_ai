import { webkit } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const browser = await webkit.launch();
const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
p.setDefaultTimeout(65000);
try {
  const base = "http://localhost:8000/api";
  const token = await (
    await p.request.post(base + "/auth/register", {
      data: {
        email: crypto.randomUUID() + "@example.com",
        password: crypto.randomUUID(),
      },
    })
  ).json();
  const headers = { Authorization: "Bearer " + token.token };
  assert.ok(token.token);
  await p.addInitScript(
    (t) => localStorage.setItem("account", JSON.stringify(t)),
    token,
  );
  const sid = (
    await (
      await p.request.post(base + "/sessions?demo=true", { headers })
    ).json()
  ).sid;
  const url = "http://localhost:5173/discovery/" + sid;
  await p.goto(url);
  const msg = "Show me the final estimate.";
  let requests = [];
  await p.route("**/chat", (route) => {
    requests.push(route.request().postDataJSON().request_id);
    if (requests.length === 1)
      return route.fulfill({
        status: 429,
        headers: {
          "retry-after": "2",
          "access-control-expose-headers": "Retry-After",
          "access-control-allow-origin": "http://localhost:5173",
        },
        json: { detail: "Simulated temporary limit." },
      });
    return route.continue();
  });
  await p.locator("textarea").fill(msg);
  await p.getByRole("button", { name: "Send", exact: true }).click();
  const retry = p.getByRole("button", { name: /Retry/ });
  await retry.waitFor();
  assert.ok(await retry.isDisabled());
  assert.equal(await p.locator("textarea").inputValue(), msg);
  await retry.click();
  await p.getByText("Generate Proposal", { exact: true }).waitFor();
  assert.equal(requests.length, 2);
  assert.equal(requests[0], requests[1]);
  await p.reload();
  await p.getByText("Generate Proposal", { exact: true }).waitFor();
  assert.equal(await p.locator(".bubble").count(), 1);
  const widths = [];
  for (const [width, height] of [
    [1440, 900],
    [1280, 800],
    [1024, 768],
    [390, 844],
  ]) {
    await p.setViewportSize({ width, height });
    const measured = await p.evaluate(
      () => document.documentElement.scrollWidth,
    );
    console.log(width, measured);
    assert.ok(measured <= width);
    widths.push(width);
  }
  fs.writeFileSync(
    "../data/evaluation/webkit.json",
    JSON.stringify(
      {
        webkit: browser.version(),
        mock429: true,
        retrySameId: true,
        restoredCount: 1,
        widths,
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
