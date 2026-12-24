import { expect, test } from '@playwright/test';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SCREENSHOTS_DIR = path.resolve(__dirname, '..', '..', 'screenshots');

test.beforeAll(() => {
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
});

test.describe('AquaSense Wastewater System — Full E2E & Screenshot Suite', () => {
  test('1. Single-sample prediction, validation, WQI gauge, probabilities, PDF, & history persistence', async ({ page }) => {
    await page.goto('/analyze');
    await expect(page.getByRole('heading', { name: 'Water Quality Analysis' })).toBeVisible();

    // Fill sample label & run valid prediction
    await page.getByLabel('Sample Label (optional)').fill('E2E-Inlet-01');
    await page.getByRole('button', { name: 'Analyse Sample' }).click();

    await expect(page.getByText('Deterministic WQI')).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('Model-Estimated Class Probabilities')).toBeVisible();
    await expect(page.getByText('Recommended Treatment Sequence')).toBeVisible();
    await expect(page.getByLabel(/WQI Gauge/)).toBeVisible();

    // Verify PDF download link responds with valid PDF
    const pdfHref = await page.getByRole('link', { name: 'PDF Report' }).getAttribute('href');
    expect(pdfHref).toBeTruthy();
    const pdfResp = await page.request.get(`http://localhost:5173${pdfHref}`);
    expect(pdfResp.status()).toBe(200);
    expect(pdfResp.headers()['content-type']).toContain('application/pdf');
    const pdfBuf = await pdfResp.body();
    expect(pdfBuf.subarray(0, 4).toString()).toBe('%PDF');

    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '02-analyze.png'), fullPage: true });

    // Input validation check (negative BOD)
    await page.locator('#param-BOD').fill('-10');
    await page.getByRole('button', { name: 'Analyse Sample' }).click();
    await expect(page.getByText(/must be ≥/i)).toBeVisible();
  });

  test('2. Overview dashboard displays live KPIs and recent analysis', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Total Analyses')).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('Average WQI')).toBeVisible();
    await expect(page.getByText('Active ML Model')).toBeVisible();
    await expect(page.getByText('Recent WQI Trend')).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '01-overview.png'), fullPage: true });
  });

  test('3. Batch CSV upload with explicit invalid-row reporting', async ({ page }) => {
    await page.goto('/batch');
    await expect(page.getByRole('heading', { name: 'Batch CSV Analysis' }).first()).toBeVisible();

    const csvPayload = [
      'Temperature,BOD,COD,Nitrate_TN,Ammonia,Inflow,Outflow,sample_label',
      '19.3,365,730,60.3,27,2.6,2.9,E2E-Batch-Good',
      '20.0,-999,700,55,25,3.0,2.5,E2E-Batch-Bad',
    ].join('\n');

    await page.locator('input[type="file"]').setInputFiles({
      name: 'e2e_batch.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from(csvPayload, 'utf-8'),
    });

    await expect(page.getByText('File Preview (first 5 rows)')).toBeVisible();
    await page.getByRole('button', { name: 'Run Batch Prediction' }).click();
    await expect(page.getByText('Invalid Rows (1)')).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('E2E-Batch-Bad').nth(1)).toBeVisible();
    await expect(page.getByText('E2E-Batch-Good').nth(1)).toBeVisible();

    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '03-batch.png'), fullPage: true });
  });

  test('4. Treatment & Reuse interactive workflow', async ({ page }) => {
    await page.goto('/treatment');
    await expect(page.getByText('Treatment Workflow Sequence')).toBeVisible({ timeout: 15000 });
    await page.getByRole('button', { name: 'Poor', exact: true }).click();
    await expect(page.getByText('Activated Carbon Adsorption').first()).toBeVisible({ timeout: 10000 });
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '04-treatment.png'), fullPage: true });
  });

  test('5. Model Performance charts & metrics', async ({ page }) => {
    await page.goto('/model');
    await expect(page.getByText('Baseline Model Comparison (Held-Out Test Set)')).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('Feature Importance (Impurity & Permutation)')).toBeVisible();
    await expect(page.getByText('One-vs-Rest ROC Curves')).toBeVisible();
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '05-model-performance.png'), fullPage: true });
  });

  test('6. Dataset Insights EDA charts & heatmaps', async ({ page }) => {
    await page.goto('/dataset');
    await expect(page.getByText('Parameter Histogram')).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('Correlation Matrix (Features & WQI)')).toBeVisible();
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '06-dataset-insights.png'), fullPage: true });
  });

  test('7. Analysis History search, CSV export, screenshot & deletion', async ({ page }) => {
    await page.goto('/history');
    await expect(page.getByText('E2E-Inlet-01')).toBeVisible({ timeout: 15000 });

    // CSV export check
    const exportHref = await page.getByRole('link', { name: 'Export CSV' }).getAttribute('href');
    expect(exportHref).toBeTruthy();
    const csvResp = await page.request.get(`http://localhost:5173${exportHref}`);
    expect(csvResp.status()).toBe(200);
    expect(csvResp.headers()['content-type']).toContain('text/csv');
    expect(await csvResp.text()).toContain('E2E-Inlet-01');

    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '07-history.png'), fullPage: true });

    // Delete E2E test records cleanly
    page.on('dialog', (dialog) => dialog.accept());
    await page.getByLabel('Select all').check();
    await page.getByRole('button', { name: /Delete \(/ }).click();
    await expect(page.getByText('No analysis records match your filters.')).toBeVisible({ timeout: 10000 });
  });

  test('8. Theme switching, mobile responsiveness & backend error handling', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Total Analyses')).toBeVisible({ timeout: 15000 });

    // Toggle dark theme
    await page.getByLabel('Toggle color theme').click();
    await expect(page.locator('html')).toHaveClass(/dark/);
    await page.getByLabel('Toggle color theme').click();
    await expect(page.locator('html')).not.toHaveClass(/dark/);

    // Mobile viewport check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByLabel('Open menu').click();
    await expect(page.getByRole('link', { name: 'Model Performance' })).toBeVisible();

    // Backend error banner handling check via route interception
    await page.route('**/api/dashboard', (route) =>
      route.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ detail: 'Simulated backend outage' }) })
    );
    await page.goto('/');
    await expect(page.getByText('Simulated backend outage')).toBeVisible({ timeout: 10000 });
  });
});
