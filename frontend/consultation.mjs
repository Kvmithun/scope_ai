import { chromium } from "playwright";
import assert from "node:assert/strict";
import fs from "node:fs";
const browser = await chromium.launch();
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
  const cases = {
    dental: [
      "Hi, I own a dental clinic in Bangalore and want to build a website. Can you help me?",
      "Patients should be able to request appointments but I will confirm them manually.",
      "I need five pages with Google Maps, WhatsApp contact and basic SEO.",
      "My budget is ₹15,000 and I want to launch within 20 days.",
      "Is there any cheaper alternative?",
      "Generate my preliminary proposal.",
    ],
    motorcycle: [
      "I own a motorcycle accessories shop and want to sell products online.",
      "I have 50 products and need UPI and card payments.",
      "My budget is ₹30,000 and I need WhatsApp automation.",
      "Actually my maximum budget is ₹20,000. Make WhatsApp automation optional.",
      "I want to launch within 30 days.",
      "What can I postpone to reduce the cost?",
      "Generate my proposal.",
    ],
    restaurant: [
      "I own a restaurant and need a website.",
      "I only want a digital menu and WhatsApp enquiries. I don't want online orders or payments.",
    ],
    saas: [
      "I want to build a subscription-based SaaS platform with user accounts, dashboards, analytics and APIs.",
    ],
    budget: ["I want a website like Amazon for ₹5,000."],
    consultation: [
      "What is a CMS?",
      "Do I really need a database?",
      "Why does an e-commerce website cost more?",
      "Can you explain payment gateway integration?",
    ],
    payments: [
      "I need online payments.",
      "I changed my mind. I don't need payments anymore.",
    ],
    document: [],
  };
  const dir = "../data/evaluation/";
  for (const [name, turns] of Object.entries(cases)) {
    if (process.argv.length > 2 && !process.argv.slice(2).includes(name))
      continue;
    const sid = (
      await (
        await p.request.post(base + "/sessions?demo=true", { headers })
      ).json()
    ).sid;
    const url = "http://localhost:5173/discovery/" + sid;
    await p.goto(url);
    let s;
    const report = { browser: browser.version(), turns: [] };
    function write() {
      fs.writeFileSync(dir + name + ".json", JSON.stringify(report, null, 2));
    }
    for (const text of turns.length ? turns : [null]) {
      await p.locator("textarea").waitFor();
      const response = p.waitForResponse(
        (r) =>
          new URL(r.url()).pathname.endsWith(text ? "/chat" : "/upload") &&
          r.request().method() == "POST",
      );
      if (text) {
        await p.locator("textarea").fill(text);
        await p.getByRole("button", { name: "Send", exact: true }).click();
      } else
        await p
          .locator("input[type=file]")
          .first()
          .setInputFiles(dir + "motorcycle.pdf");
      let res = await response;
      if (
        res.status() === 502 ||
        (res.status() === 429 && Number(res.headers()["retry-after"]) <= 45)
      ) {
        const delay = Number(res.headers()["retry-after"] || 5);
        console.log("Retry after", delay);
        await p.waitForTimeout((delay + 4) * 1000);
        const retryResponse = p.waitForResponse(
          (r) => r.url() === res.url() && r.request().method() === "POST",
        );
        await p.getByRole("button", { name: "Retry", exact: true }).click();
        res = await retryResponse;
        (report.retries ??= []).push({ delay, status: res.status() });
      }
      s = await res.json();
      if (!res.ok()) {
        report.error = [res.status(), s.detail, res.headers()["retry-after"]];
        write();
        console.log(report.error);
        if (res.status() == 429) process.exitCode = 2;
        break;
      }
      const { scope, title, estimate, used_groq, reply, intent } = s;
      report.turns.push({ text, reply, used_groq, intent });
      Object.assign(report, { scope, title, estimate });
      write();
      console.log(
        name,
        used_groq,
        intent,
        title,
        estimate.regular,
        reply.slice(0, 70),
      );
      await p
        .locator(".bubble")
        .nth(report.turns.length - 1)
        .waitFor();
      if (name === "dental" && report.turns.length === 1) {
        await p.waitForTimeout(2000);
        await p.screenshot({ path: "../screenshots/discovery.png" });
      }
      if (used_groq) await p.waitForTimeout(12500);
    }
    if (process.exitCode) break;
    if (!s.scope) continue;
    await p.reload();
    await p
      .locator(".bubble")
      .nth(report.turns.length - 1)
      .waitFor();
    await p.getByText("Previous sessions", { exact: true }).first().click();
    await p
      .locator('a[href="/discovery/' + sid + '"]')
      .first()
      .click({ timeout: 12000 });
    await p
      .locator(".bubble")
      .nth(report.turns.length - 1)
      .waitFor();
    const restored = await (
      await p.request.get(base + "/sessions/" + sid, { headers })
    ).json();
    for (const k of ["scope", "messages", "estimate"])
      assert.deepEqual(restored[k], s[k]);
    report.restored = true;
    write();
    if (["dental", "motorcycle"].includes(name)) {
      for (const [width, height] of [
        [1440, 900],
        [1280, 800],
        [1024, 768],
        [390, 844],
      ]) {
        await p.setViewportSize({ width, height });
        await p.evaluate(() => {
          const el = document.querySelector(".messages");
          el.scrollTop = el.scrollHeight;
        });
        await p.waitForTimeout(600);
        await p.screenshot({ path: "../screenshots/" + name + width + ".png" });
        console.log(
          width,
          await p.evaluate(() => document.documentElement.scrollWidth),
        );
      }
      await p.setViewportSize({ width: 1440, height: 900 });
      await p.getByText("Generate Proposal", { exact: true }).click();
      await p.getByText("pdf", { exact: true }).first().waitFor();
      const file = p.waitForEvent("download");
      await p.getByText("pdf", { exact: true }).first().click();
      await (await file).saveAs(dir + name + ".pdf");
      if (name === "motorcycle") {
        await p.locator(".tabs a[href^='/estimate/']").click();
        await p
          .getByText("Regular shortfall", { exact: false })
          .first()
          .waitFor();
        await p.waitForTimeout(1800);
        await p.screenshot({ path: "../screenshots/estimate.png" });
      }
      report.downloaded = true;
      write();
    }
  }
} finally {
  await browser.close();
}
