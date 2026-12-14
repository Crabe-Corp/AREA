import { expect, test } from '@playwright/test';
import { registerVerifyAndLogin } from './helpers';

test.describe('2. Authentification locale (MVP-07 : Register → Mailpit → Verify → Login → Logout)', () => {
  test('cycle complet inscription, vérification email, connexion, /me et déconnexion', async ({
    page,
    request,
  }) => {
    const { email, accessToken } = await registerVerifyAndLogin(page, request, 'auth');

    // /api/v1/auth/me doit reconnaître le JWT et confirmer is_verified=true
    const meRes = await request.get('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    expect(meRes.status()).toBe(200);
    const me = (await meRes.json()) as { email: string; is_verified: boolean };
    expect(me.email).toBe(email);
    expect(me.is_verified).toBe(true);

    // Mauvais mot de passe doit être rejeté (401)
    const badLoginRes = await request.post('/api/v1/auth/login', {
      data: { email, password: 'WrongPassword999!' },
    });
    expect(badLoginRes.status()).toBe(401);

    // Déconnexion via /api/v1/auth/logout révoque le refresh token
    const refreshToken = await page.evaluate(() =>
      window.localStorage.getItem('solar_refresh_token'),
    );
    expect(refreshToken).toBeTruthy();

    const logoutRes = await request.post('/api/v1/auth/logout', {
      data: { refresh_token: refreshToken },
    });
    expect(logoutRes.status()).toBe(200);

    // Le refresh token révoqué ne doit plus fonctionner
    const refreshAfterLogout = await request.post('/api/v1/auth/refresh', {
      data: { refresh_token: refreshToken },
    });
    expect(refreshAfterLogout.status()).toBe(401);
  });
});
