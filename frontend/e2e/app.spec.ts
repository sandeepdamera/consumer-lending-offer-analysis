import { expect, test } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

test.describe('Lending Offer Analytics', () => {
  test('raw to adjusted toggle and risk navigation', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('heading', { name: /Which offer layout/i })).toBeVisible()
    await page.getByRole('button', { name: 'Raw' }).click()
    await expect(page.getByText('Raw comparison has no risk-adjusted confidence interval')).toBeVisible()
    await page.getByRole('button', { name: 'Risk-adjusted' }).click()
    await page.getByRole('link', { name: 'HIGH risk segment' }).click()
    await expect(page).toHaveURL(/segments\?risk=HIGH/)
    await expect(page.getByRole('heading', { name: 'Segment Explorer' })).toBeVisible()
  })

  test('bookmark filters and scenario save', async ({ page, browserName }) => {
    await page.goto('/segments?risk=HIGH&wave=2&outcome=funded_loans')
    await expect(page.getByRole('button', { name: 'HIGH' })).toHaveAttribute('class', /bg-navy/)
    await page.goto('/pilot')
    await page.locator('#offer_volume').fill('40000')
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByText(/vol 40000/).first()).toBeVisible({ timeout: 10000 })

    await page.goto('/exports')
    const downloadPromise = page.waitForEvent('download')
    await page.getByRole('link', { name: /Excel workbook/i }).click()
    const download = await downloadPromise
    expect(download.suggestedFilename()).toContain('xlsx')
    test.info().attach('download', { body: browserName, contentType: 'text/plain' })
  })

  test('mobile layout has no horizontal page overflow', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/')
    const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth)
    const clientWidth = await page.evaluate(() => document.documentElement.clientWidth)
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 2)
  })

  test('capture overview screenshot for docs', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('button', { name: 'Risk-adjusted' }).click()
    const shotDirs = [
      path.resolve(path.join('..', 'docs', 'screenshots')),
      path.resolve(path.join('..', 'docs', 'images')),
    ]
    for (const shotDir of shotDirs) {
      fs.mkdirSync(shotDir, { recursive: true })
      await page.screenshot({
        path: path.join(shotDir, shotDir.endsWith('images') ? 'overview-adjusted.png' : 'overview-desktop.png'),
        fullPage: true,
      })
    }
  })
})