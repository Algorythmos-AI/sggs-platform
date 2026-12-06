import { test, expect } from '@playwright/test';
import gateway from '../../gateway/routes.json' with { type: 'json' };
import en from '../src/i18n/messages/en.json' with { type: 'json' };
import pa from '../src/i18n/messages/pa.json' with { type: 'json' };
import fr from '../src/i18n/messages/fr.json' with { type: 'json' };

// Once the Hukamnama is launched (production.hukamnama_api, src/hukamnama.ts HUKAMNAMA_LIVE), every
// marketing page reaches the day's page, /{lang}/hukamnama, from the top bar (the desktop row and
// the menu sheet) and the footer, and the home page's hero carries one card that links to it and to
// the API's page, /{lang}/developers. The labels are interface text: never Gurbani, never "official".
// The card's static form is what these tests read (its same-origin JSON is answered 503 here); the
// filled form is tested on its own below, from a mocked /hukamnama-card.json.

const LIVE = !!(gateway as { production?: { hukamnama_api?: string } }).production?.hukamnama_api;
const CATALOGS = { en, pa, fr } as const;
const LANGS = Object.keys(CATALOGS) as (keyof typeof CATALOGS)[];

test.skip(!LIVE, 'the Hukamnama is not launched in production');

test('the labels are interface text only', () => {
  for (const lang of LANGS) {
    const c = CATALOGS[lang];
    for (const s of [c.nav.hukamnama, c.home.hukamnama.link, c.home.hukamnama.latest, c.home.hukamnama.developers]) {
      expect(s).not.toMatch(/official|officiel|ਅਧਿਕਾਰਤ/i);
      expect(s).not.toMatch(/[॥ੴ]/);
    }
  }
});

for (const lang of LANGS) {
  const c = CATALOGS[lang];
  const hk = `/${lang}/hukamnama`;
  const dev = `/${lang}/developers`;

  test.describe(`${lang}`, () => {
    test('the desktop row, the footer and the home card link the Hukamnama', async ({ page, isMobile }) => {
      test.skip(isMobile, 'desktop row');
      await page.setViewportSize({ width: 1600, height: 900 });
      await page.route('**/hukamnama-card.json*', (r) => r.fulfill({ status: 503, body: '{}' }));
      await page.goto(`/${lang}`);
      const navLink = page.locator(`#mnav .mnav-links a[href="${hk}"]`);
      await expect(navLink).toBeVisible();
      await expect(navLink).toHaveText(c.nav.hukamnama);
      await expect(navLink).not.toHaveAttribute('data-astro-prefetch', /.*/);
      await expect(page.locator(`.mfoot-nav a[href="${hk}"]`)).toHaveText(c.nav.hukamnama);
      await expect(page.locator(`.mfoot-nav a[href="${dev}"]`)).toHaveCount(1);
      const card = page.locator('#top [data-hk-card]');
      await expect(card).toHaveCount(1);
      await expect(card).toBeInViewport();                      // above the fold
      await expect(card).toHaveAttribute('data-filled', 'static');
      await expect(card.locator(`.hkh-title a[href="${hk}"]`)).toHaveText(c.home.hukamnama.link);
      await expect(card.locator(`a[href="${dev}"]`)).toHaveText(c.home.hukamnama.developers);
      // Another marketing page carries the same item.
      await page.goto(`/${lang}/features`);
      await expect(page.locator(`#mnav .mnav-links a[href="${hk}"]`)).toBeVisible();
    });

    test('the menu sheet links the Hukamnama on a phone', async ({ page, isMobile }) => {
      test.skip(!isMobile, 'menu sheet');
      await page.setViewportSize({ width: 375, height: 812 });
      await page.route('**/hukamnama-card.json*', (r) => r.fulfill({ status: 503, body: '{}' }));
      await page.goto(`/${lang}`);
      await page.locator('#mnav .burger').click();
      const link = page.locator(`#mobileMenu .mm-links a[href="${hk}"]`);
      await expect(link).toBeVisible();
      await expect(link).toHaveText(c.nav.hukamnama);
      await expect(page.locator(`#mobileMenu .mm-sub a[href="${dev}"]`)).toBeVisible();
      await page.keyboard.press('Escape');
      const card = page.locator('#top [data-hk-card]');
      await card.scrollIntoViewIfNeeded();
      await expect(card.locator(`.hkh-title a[href="${hk}"]`)).toBeVisible();
      await expect(card.locator(`a[href="${dev}"]`)).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    });
  });
}

test.describe('the hero card, filled from /hukamnama-card.json', () => {
  test.skip(({ isMobile }) => isMobile, 'desktop is enough: the script is the same');
  const day = (over: Record<string, unknown> = {}) => ({
    status: 'today', date: '2026-12-05', date_label: '5 December 2026', ang: 696, raag: 'x',
    citation: 'Sri Guru Granth Sahib Ji · Ang 696', opening_gurmukhi: 'ਮੇਰੈ <b>x</b> ॥',
    url: '/en/hukamnama/2026-12-05', ...over });

  test('today: the date, the Ang and the whole line as text, links to the day', async ({ page }) => {
    await page.route('**/hukamnama-card.json*', (r) => r.fulfill({ json: day() }));
    await page.goto('/en');
    const card = page.locator('#top [data-hk-card]');
    await expect(card).toHaveAttribute('data-filled', 'today');
    await expect(card.locator('.hkh-title a')).toHaveText(en.home.hukamnama.link);
    await expect(card.locator('[data-hk-meta]')).toHaveText('5 December 2026 · Sri Guru Granth Sahib Ji · Ang 696');
    await expect(card.locator('[data-hk-line]')).toHaveText('ਮੇਰੈ <b>x</b> ॥');      // set as text, never as HTML
    await expect(card.locator('[data-hk-line] b')).toHaveCount(0);
    await expect(card.locator('[data-hk-line]')).toHaveAttribute('lang', 'pa');
    for (const a of await card.locator('[data-hk-link]').all()) await expect(a).toHaveAttribute('href', '/en/hukamnama/2026-12-05');
  });

  test('before the morning: the latest day is never called today', async ({ page }) => {
    await page.route('**/hukamnama-card.json*', (r) => r.fulfill({ json: day({ status: 'latest' }) }));
    await page.goto('/en');
    const card = page.locator('#top [data-hk-card]');
    await expect(card).toHaveAttribute('data-filled', 'latest');
    await expect(card.locator('.hkh-title a')).toHaveText(en.home.hukamnama.latest);
  });

  test('an answer of an unexpected shape leaves the static card', async ({ page }) => {
    await page.route('**/hukamnama-card.json*', (r) => r.fulfill({ json: day({ url: 'https://evil.example/x' }) }));
    await page.goto('/en');
    const card = page.locator('#top [data-hk-card]');
    await expect(card).toHaveAttribute('data-filled', 'static');
    await expect(card.locator('[data-hk-line]')).toBeHidden();
    await expect(card.locator('.hkh-title a')).toHaveAttribute('href', '/en/hukamnama');
  });
});
