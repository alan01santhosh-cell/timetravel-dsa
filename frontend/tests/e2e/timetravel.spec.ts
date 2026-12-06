import { test, expect } from "@playwright/test";

test.describe("TimeTravel DSA E2E", () => {
  test("selects algorithm, runs sys.settrace, scrubs timeline, and profiles complexity", async ({
    page,
  }) => {
    await page.goto("/");

    // Wait for presets to load from backend
    const presetSelect = page.getByTestId("preset-select");
    await expect(presetSelect).toBeVisible();
    await expect(presetSelect.locator("option")).toHaveCount(7, {
      timeout: 15000,
    });

    // Select Binary Search and run trace
    await presetSelect.selectOption("binary_search");
    await page.getByTestId("btn-run-trace").click();

    // Verify trace viewer and step counter appear with real steps
    const stepCounter = page.getByTestId("step-counter");
    await expect(stepCounter).toContainText(/^Step 1 \/ \d+/, {
      timeout: 15000,
    });
    await expect(page.getByTestId("code-trace-viewer")).toBeVisible();
    await expect(page.getByTestId("array-viz-arr")).toBeVisible();

    const initialLine = await page
      .getByTestId("active-line-badge")
      .textContent();

    // Step forward twice and verify step counter & active line/locals update
    await page.getByTestId("btn-step-forward").click();
    await expect(stepCounter).toContainText(/^Step 2 \/ \d+/);

    await page.getByTestId("btn-step-forward").click();
    await expect(stepCounter).toContainText(/^Step 3 \/ \d+/);

    const nextLine = await page.getByTestId("active-line-badge").textContent();
    expect(nextLine).not.toBe(initialLine);
    await expect(page.getByTestId("locals-inspector")).toContainText("left");

    // Step back returns to Step 2
    await page.getByTestId("btn-step-back").click();
    await expect(stepCounter).toContainText(/^Step 2 \/ \d+/);

    // Switch to Two Sum and run empirical complexity profiler
    await presetSelect.selectOption("two_sum");
    await page.getByTestId("btn-run-profile").click();

    await expect(page.getByTestId("complexity-panel")).toBeVisible({
      timeout: 15000,
    });
    await expect(page.getByTestId("complexity-svg")).toBeVisible();
    await expect(page.getByTestId("best-fit-badge")).toHaveText("O(n)");
  });
});
