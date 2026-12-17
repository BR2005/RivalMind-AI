import { test, expect } from "@playwright/test";
test("research, mind change, decision, outcome and exports", async ({
  page,
  request,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(err.message));
  const reset = await request.post("http://127.0.0.1:8019/api/demo/reset", {
    data: { confirm: true },
  });
  expect(reset.ok()).toBeTruthy();
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  const link = (name: string) =>
    page.getByRole("link", { name, exact: true }).first();
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Intelligence overview" }),
  ).toBeVisible();
  await expect(page.getByText("Demo Mode — Synthetic Data")).toBeVisible();
  await link("Settings").click();
  await page.getByLabel("Company name").fill("Northwind Studio");
  await page.getByLabel("Target customers").fill("Independent retailers");
  await btn("Save profile").click();
  await expect(page.getByText("Company profile saved")).toBeVisible();
  await link("Competitors").click();
  await page.getByRole("button", { name: /CyberNova AI security/ }).click();
  await link("New Research").click();
  await btn("CyberNova").click();
  await btn("Start Research").click();
  await expect(page.getByText("Discovering company")).toBeVisible();
  await expect(page.getByText(/Researching historical activities/)).toHaveCount(
    6,
  );
  await link("Open report").click();
  await expect(
    page.getByRole("heading", { name: "CyberNova intelligence report" }),
  ).toBeVisible();
  for (const ext of ["PDF", "JSON"]) {
    const download = page.waitForEvent("download");
    await btn("Download " + ext).click();
    const file = await download;
    expect(file.suggestedFilename()).toMatch(
      new RegExp(ext.toLowerCase() + "$"),
    );
    expect(await file.failure()).toBeNull();
  }
  await link("Historical Replay").click();
  await btn("Jan").click();
  await expect(page.getByText("Forecast", { exact: true })).toBeVisible();
  await expect(
    page.getByText(/private beta documentation|will not launch in February/i),
  ).toHaveCount(0);
  await btn("Mar").click();
  await expect(page.getByText("Abstain", { exact: true })).toBeVisible();
  await btn("Memory ON").click();
  await expect(page.getByText("Forecast", { exact: true })).toBeVisible();
  await link("Compare memory").click();
  await expect(page.getByText("Without Hindsight Memory")).toBeVisible();
  await expect(page.getByText("Abstain", { exact: true })).toBeVisible();
  await btn("Jun").click();
  await expect(
    page.getByText("Confirmed", { exact: true }).first(),
  ).toBeVisible();
  await link("Product Predictions").click();
  await expect(
    page.getByText("Unresolved", { exact: true }).last(),
  ).toBeVisible();
  await link("Strategy Advisor").click();
  await btn("Record decision").first().click();
  await page
    .getByLabel("Reason or modified action")
    .fill("Small trial for a defined segment");
  await page.getByLabel("Implementation status").selectOption("Implemented");
  await btn("Save decision").click();
  await expect(page.getByText("Decision recorded")).toBeVisible();
  await link("Decision Memory").click();
  await btn("Record outcome").click();
  await page.getByLabel("Baseline").fill("100");
  await page.getByLabel("Updated value").fill("150");
  await btn("Save outcome").click();
  await expect(page.getByText(/100 → 150/)).toBeVisible();
  await link("Memory Explorer").click();
  await btn("Recall").click();
  await expect(
    page.getByText("Offline simulation uses the local record history.", {
      exact: false,
    }),
  ).toBeVisible();
  await btn("Ask RivalMind").click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Ask RivalMind" })
    .click();
  await expect(page.getByText(/Local evidence summary/)).toBeVisible();
  expect(errors).toEqual([]);
});
test("mobile navigation, theme and demo controls", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Toggle theme" }).click();
  await expect(page.locator(".app")).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("button", { name: "Run Demo" }).click();
  await page.getByRole("button", { name: "Pause" }).click();
  for (const path of [
    "replay",
    "evaluation",
    "timeline",
    "competitors",
    "settings",
    "settings/usage",
    "forecasts",
    "memory",
    "reports",
    "strategy",
    "decisions",
    "research",
    "",
  ]) {
    await page.goto("/" + path);
    await expect(page.locator("h1")).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      path,
    ).toBeLessThanOrEqual(390);
  }
});
