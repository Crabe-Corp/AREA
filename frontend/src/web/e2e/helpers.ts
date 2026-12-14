import fs from 'node:fs';
import path from 'node:path';
import { expect, type APIRequestContext, type Page } from '@playwright/test';

export const BASE_URL = process.env.E2E_BASE_URL ?? 'http://localhost:8081';
export const MAILPIT_URL = process.env.E2E_MAILPIT_URL ?? 'http://localhost:8025';

interface MailpitAddress {
  Address?: string;
}

interface MailpitMessageSummary {
  ID: string;
  To?: MailpitAddress[];
}

interface MailpitListResponse {
  messages?: MailpitMessageSummary[];
}

interface MailpitMessageDetail {
  Text?: string;
  HTML?: string;
}

export function uniqueTestEmail(prefix = 'e2e'): string {
  const stamp = `${Date.now()}-${Math.floor(Math.random() * 10000)}`;
  return `${prefix}-${stamp}@example.com`;
}

export async function waitForVerificationUrl(
  request: APIRequestContext,
  email: string,
  timeoutMs = 15_000,
): Promise<string> {
  const deadline = Date.now() + timeoutMs;
  const target = email.toLowerCase();

  while (Date.now() < deadline) {
    const listRes = await request.get(`${MAILPIT_URL}/api/v1/messages`);
    if (listRes.ok()) {
      const data = (await listRes.json()) as MailpitListResponse;
      const match = (data.messages ?? []).find((msg) =>
        (msg.To ?? []).some((to) => (to.Address ?? '').toLowerCase() === target),
      );
      if (match) {
        const detailRes = await request.get(`${MAILPIT_URL}/api/v1/message/${match.ID}`);
        if (detailRes.ok()) {
          const detail = (await detailRes.json()) as MailpitMessageDetail;
          const body = `${detail.Text ?? ''}\n${detail.HTML ?? ''}`;
          const linkMatch = body.match(/https?:\/\/[^\s"'<>]+verify-email\?token=[A-Za-z0-9._-]+/);
          if (linkMatch) {
            return linkMatch[0];
          }
        }
      }
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
  }

  throw new Error(`Verification email not found in Mailpit (${MAILPIT_URL}) for ${email}`);
}

export async function registerVerifyAndLogin(
  page: Page,
  request: APIRequestContext,
  prefix = 'e2e',
): Promise<{ email: string; password: string; accessToken: string }> {
  const email = uniqueTestEmail(prefix);
  const password = 'SuperE2EPassword123!';

  await page.goto('/register');
  await page.locator('#reg-name').fill('Joseph E2E');
  await page.locator('#reg-email').fill(email);
  await page.locator('#reg-password').fill(password);
  await page.locator('#reg-terms').check();
  await page.locator('form button[type="submit"]').click();

  const verifyUrl = await waitForVerificationUrl(request, email);
  await page.goto(verifyUrl);
  await expect(page).toHaveURL(/\/login/);

  await page.locator('#login-email').fill(email);
  await page.locator('#login-password').fill(password);
  await page.locator('form button[type="submit"]').click();

  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 15_000 });

  const accessToken = await page.evaluate(() => window.localStorage.getItem('solar_access_token'));
  expect(accessToken).toBeTruthy();

  return { email, password, accessToken: accessToken as string };
}

interface CachedSession {
  email: string;
  password: string;
  accessToken: string;
  refreshToken: string | null;
  userJson: string | null;
}

const SESSION_CACHE_FILE = path.join(process.cwd(), 'test-results', '.e2e-session.json');

async function loadValidCachedSession(
  request: APIRequestContext,
): Promise<CachedSession | null> {
  if (!fs.existsSync(SESSION_CACHE_FILE)) return null;
  try {
    const parsed = JSON.parse(fs.readFileSync(SESSION_CACHE_FILE, 'utf-8')) as CachedSession;
    if (!parsed.accessToken) return null;
    const meRes = await request.get('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${parsed.accessToken}` },
    });
    return meRes.ok() ? parsed : null;
  } catch {
    return null;
  }
}

/**
 * Reuse one verified session across non-auth specs (03-services, 04-workflow)
 * so consecutive E2E tests do not trip the backend auth rate limiter.
 */
export async function ensureAuthenticatedSession(
  page: Page,
  request: APIRequestContext,
): Promise<{ email: string; accessToken: string }> {
  const existing = await loadValidCachedSession(request);
  if (existing) {
    await page.addInitScript(
      ({ accessToken, refreshToken, userJson }) => {
        window.localStorage.setItem('solar_access_token', accessToken);
        if (refreshToken) window.localStorage.setItem('solar_refresh_token', refreshToken);
        if (userJson) window.localStorage.setItem('solar_user', userJson);
      },
      {
        accessToken: existing.accessToken,
        refreshToken: existing.refreshToken,
        userJson: existing.userJson,
      },
    );
    return { email: existing.email, accessToken: existing.accessToken };
  }

  const created = await registerVerifyAndLogin(page, request, 'shared');
  const storage = await page.evaluate(() => ({
    refreshToken: window.localStorage.getItem('solar_refresh_token'),
    userJson: window.localStorage.getItem('solar_user'),
  }));
  const session: CachedSession = {
    ...created,
    refreshToken: storage.refreshToken,
    userJson: storage.userJson,
  };
  fs.mkdirSync(path.dirname(SESSION_CACHE_FILE), { recursive: true });
  fs.writeFileSync(SESSION_CACHE_FILE, JSON.stringify(session), 'utf-8');
  return { email: session.email, accessToken: session.accessToken };
}
