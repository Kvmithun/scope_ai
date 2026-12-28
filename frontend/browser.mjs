import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const b = await chromium.launch();
try {
  const p = await b.newPage({ viewport: { width: 1440, height: 960 } });
  p.setDefaultTimeout(12000);
  p.on("pageerror", (e) => console.log(e.message));
  p.on("response", (r) => {
    if (r.status() >= 400) console.log(r.status(), r.url());
  });
  const url = "http://localhost:5173";
  const shot = async (n) => {
    await p.waitForTimeout(750);
    await p.screenshot({
      path: "../screenshots/" + n + ".png",
      fullPage: true,
    });
  };
  const click = (s) => p.getByText(s, { exact: true }).first().click();
  await p.goto(url);
  await shot("landing");
  await click("Try demo");
  await p.getByText("E-commerce Website", { exact: true }).first().waitFor();
  await shot("discovery");
  await click("requirements");
  await p.getByText("Requirements review").waitFor();
  await shot("requirements");
  await click("Save & recalculate");

  await p.waitForTimeout(800);
  await click("package");
  await shot("package");
  await click("estimate");
  await p.getByText(/₹42,998/).first().waitFor();
  if(new Date()<new Date("2027-01-31T23:59:59+05:30")) await p.getByText(/₹27,998/).waitFor();
  await shot("estimate");
  await click("Preview proposal");
  await click("Generate proposal");
  const file = p.waitForEvent("download");
  await click("pdf");
  assert.ok(await (await file).createReadStream());
  await (await file).saveAs("../data/evaluation/example-proposal.pdf");
  await click("Read saved proposal");
  await p.getByText("Functional scope",{exact:true}).waitFor();
  await shot("proposal");
  await click("upload");
  await p.locator("input[type=file]").setInputFiles("../data/samples/01.pdf");
  await p.getByText(/Analysed/).waitFor();
  await shot("upload");
  await click("Previous sessions");
  await p
    .getByText(/I own a motorcycle/)
    .first()
    .click();
  await p.reload();
  await p
    .getByText(/I own a motorcycle/)
    .first()
    .waitFor();
  await p.setViewportSize({ width: 390, height: 844 });
  await shot("mobile");
  assert.ok(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
  await p.setViewportSize({ width: 1440, height: 960 });
  if (process.env.ADMIN_EMAIL) {
    await p.goto(url + "/admin-login");
    await p.locator("input[type=email]").fill(process.env.ADMIN_EMAIL);
    await p.locator("input[type=password]").fill(process.env.ADMIN_PASSWORD);
    await click("Sign in");
    await click("Client projects ↔");
    await p.getByText("Package distribution").waitFor();
    await shot("dashboard");
    await click("AI evaluation");
    await p.getByText("Synthetic evaluation").waitFor();
    await shot("evaluation");
  }
  fs.writeFileSync(
    "../data/evaluation/browser.json",
    JSON.stringify({
      chromium: b.version(),
      demo: true,
      pdf: true,
      upload: true,
      restoration: true,
      mobileWidth: 390,
      admin: !!process.env.ADMIN_EMAIL,
    }),
  );
} finally {
  await b.close();
}
