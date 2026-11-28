import { test, expect } from "@playwright/test";
test("administrator completes research workflow", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByLabel("Username", { exact: true })).toBeVisible();
  const setup = page.getByLabel("Setup token");
  if (await setup.isVisible())
    await setup.fill(process.env.NEURALCITY_SETUP_TOKEN!);
  await page
    .getByLabel("Username", { exact: true })
    .fill(process.env.E2E_USERNAME || "e2e-researcher");
  await page
    .getByLabel("Password", { exact: true })
    .fill(process.env.E2E_PASSWORD!);
  await page.getByRole("button", { name: /Sign in|Create account/ }).click();
  await expect(
    page.getByRole("heading", { name: "City overview." }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "City network" }),
  ).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Volume \/ 5 min/ }),
  ).toBeVisible();
  await page.screenshot({
    path: "../../docs/screenshots/overview.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Scenarios", exact: true }).click();
  await page.getByRole("button", { name: "Run comparison" }).click();
  await expect(
    page.getByText("Fixed-time baseline", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Training center", exact: true })
    .click();
  await page.getByRole("button", { name: "Train traffic model" }).click();
  await expect(
    page.getByRole("button", { name: "Approve & promote" }).first(),
  ).toBeVisible({ timeout: 30000 });
  await page.getByRole("button", { name: "Incidents", exact: true }).click();
  await page
    .getByLabel("Observation", { exact: true })
    .fill("E2E road inspection");
  await page.getByRole("button", { name: "Report incident" }).click();
  await expect(page.getByText("E2E road inspection")).toBeVisible();
  await page
    .getByRole("button", { name: "Resolve", exact: true })
    .last()
    .click();
  await page.getByRole("button", { name: "Reports", exact: true }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: /CSV/ }).click();
  expect((await download).suggestedFilename()).toContain(".csv");
  for (const name of [
    "Live traffic",
    "Cameras",
    "Traffic prediction",
    "Infrastructure",
    "Air quality",
    "Digital twin",
    "Model comparison",
    "Model monitoring",
    "Historical analytics",
    "Administration",
    "Audit logs",
    "System health",
  ]) {
    await page.getByRole("button", { name, exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText(name);
    await expect(page.locator(".error[role=alert]")).toHaveCount(0);
  }
  await page
    .getByRole("button", { name: "City overview", exact: true })
    .click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("heading", { name: "City network" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: "../../docs/screenshots/mobile.png",
    fullPage: true,
  });
});
