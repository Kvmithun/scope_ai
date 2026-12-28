import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const browser = await chromium.launch();
const p = await browser.newPage({ viewport: { width: 1440, height: 960 } });
p.setDefaultTimeout(35000);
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
  const sid = (
    await (
      await p.request.post(base + "/sessions?demo=true", { headers })
    ).json()
  ).sid;
  await p.addInitScript(
    (t) => localStorage.setItem("account", JSON.stringify(t)),
    token,
  );
  await p.goto("http://localhost:5173/discovery/" + sid);
  const turns = [
    "I own a motorcycle accessory store. I selected Launch Website but need e-commerce with 50 products, UPI and card payments, WhatsApp automation for orders. My budget is ₹30,000.",
    "My maximum budget is now ₹20,000. WhatsApp automation is optional. I want to launch within 30 days.",
    "Can you suggest a cheaper alternative?",
    "Generate my preliminary proposal.",
  ];
  let s;
  for (const text of turns) {
    await p.locator("textarea").fill(text);
    const response = p.waitForResponse(
      (r) => r.url().endsWith("/chat") && r.request().method() == "POST",
    );
    await p.getByRole("button", { name: "Send", exact: true }).click();
    s = await (await response).json();
    if (!s.scope) throw Error(s.detail);
    console.log(
      s.used_groq,
      s.intent,
      s.scope.budget_max,
      s.scope.deadline,
      s.estimate.package,
      s.estimate.regular,
      s.estimate.unknown,
      s.reply.slice(0, 130),
    );
    await p
      .locator(".bubble")
      .last()
      .getByText(text, { exact: true })
      .or(p.locator(".bubble").filter({ hasText: text }))
      .first()
      .waitFor();
    await p.locator(".toast").waitFor({ state: "hidden" });
  }
  await p.reload();
  await p.getByText("Generate Proposal", { exact: true }).waitFor();
  await p.screenshot({
    path: "../screenshots/corrected-chat.png",
    fullPage: true,
  });
  const panel = await p.locator(".brief").innerText();
  assert.match(panel, /₹20,000/);
  assert.match(panel, /30 days/);
  assert.match(panel, /WhatsApp automation/i);
  assert.equal(s.title, "Motorcycle Accessories E-commerce Store");
  assert.equal(s.estimate.difference, -19999);
  assert.equal(s.estimate.items.length, 0);
  assert.ok(s.estimate.unknown.includes("25 extra products"));
  assert.equal(new Set(s.messages.map((m) => m.reply)).size, 4);
  assert.match(s.messages[2].reply, /Launch Website/);
  await p.getByText("Generate Proposal", { exact: true }).click();
  await p.getByText("pdf", { exact: true }).first().waitFor();
  await p.locator(".toast").waitFor({ state: "hidden" });
  const file = p.waitForEvent("download");
  await p.getByText("pdf", { exact: true }).first().click();
  await (await file).saveAs("../corrected-proposal.pdf");
  const restored = await (
    await p.request.get(base + "/sessions/" + sid, { headers })
  ).json();
  assert.equal(restored.scope.budget_max, 20000);
  assert.equal(restored.versions.length, 1);
  assert.deepEqual(restored.scope, s.scope);
  fs.writeFileSync(
    "../data/evaluation/conversation.json",
    JSON.stringify(
      {
        browser: browser.version(),
        provider: await (await p.request.get(base + "/health")).json(),
        turns: restored.messages.map((m) => m.intent),
        budget: restored.scope.budget_max,
        optional: restored.scope.optional_features,
        deadline: restored.scope.deadline,
        estimate: restored.estimate,
        versions: restored.versions.length,
        refresh: true,
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
