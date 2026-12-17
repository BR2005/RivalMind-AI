import { test, expect } from "@playwright/test";
test("review evidence, monitoring, simulation and reset", async ({ page }) => {
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  await page.goto("/competitors");
  await button("Weekly").click();
  await expect(button("Weekly")).toHaveAttribute("aria-pressed", "true");
  await button("Paused").click();
  await expect(button("Paused")).toHaveAttribute("aria-pressed", "true");
  await button("Monitor Now").click();
  await expect(page.getByRole("link", { name: "Open report" })).toBeVisible();
  await button("View evidence and add sources").click();
  await button("Add evidence").click();
  await page.getByLabel("Source title").fill("Second private beta preview");
  await page
    .getByLabel("Public URL")
    .fill("https://cybernova.example/private-demo");
  await page.getByLabel("Publication date").fill("2026-03-26");
  await page.getByLabel("Original excerpt").fill("New beta documentation.");
  await page.getByLabel("I verified").check();
  await button("Save evidence").click();
  await page.getByText("Second private beta preview").click();
  await expect(page.getByText("New beta documentation.")).toBeVisible();
  await button("Close").click();
  await page.getByRole("link", { name: "Historical Replay" }).click();
  await expect(page.getByText("Forecast", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Strategy Advisor" }).click();
  await button("What-if simulator").click();
  await button("Calculate scenarios").click();
  await expect(page.getByRole("cell", { name: "3135" })).toBeVisible();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  page.once("dialog", (d) => d.dismiss());
  await button("Reset Demo").click();
  page.once("dialog", (d) => d.accept());
  await button("Reset Demo").click();
  await expect(page.getByText("Demo restored")).toBeVisible();
  await page.getByRole("link", { name: "Historical Replay" }).click();
  await expect(page.getByText("Abstain", { exact: true })).toBeVisible();
});
