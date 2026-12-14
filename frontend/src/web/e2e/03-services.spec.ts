import { expect, test } from '@playwright/test';
import { ensureAuthenticatedSession } from './helpers';

test.describe('3. Services externes (MVP-09 : Config OAuth2 UI + Clés API Discord)', () => {
  test('configure un service OAuth2 custom et connecte/déconnecte Discord via UI', async ({
    page,
    request,
  }) => {
    const { accessToken } = await ensureAuthenticatedSession(page, request);
    const authHeaders = { Authorization: `Bearer ${accessToken}` };

    await page.goto('/services');
    const addOAuthBtn = page.getByRole('button', {
      name: /\+ (Ajouter un service OAuth2|Add OAuth2 service)/i,
    });
    await expect(addOAuthBtn).toBeVisible();

    // 1. Configurer un nouveau service OAuth2 via le formulaire Web
    await addOAuthBtn.click();
    const customSlug = `e2e-spotify-${Date.now()}`;
    await page.locator('#oauth-slug').fill(customSlug);
    await page.locator('#oauth-display-name').fill('Spotify E2E');
    await page.locator('#oauth-client-id').fill('e2e-sp-client-id');
    await page.locator('#oauth-client-secret').fill('e2e-sp-super-secret');
    await page.locator('#oauth-authorize-url').fill('https://accounts.spotify.com/authorize');
    await page.locator('#oauth-token-url').fill('https://accounts.spotify.com/api/token');
    await page.locator('#oauth-scopes').fill('user-read-email, playlist-modify-public');
    await page.locator('section.panel-card form button[type="submit"]').click();

    await expect(page.locator('section.panel-card .status-badge.is-success')).toBeVisible();

    // Vérifier que le secret n'est jamais exposé en clair côté API
    const cfgRes = await request.get(`/api/v1/services/${customSlug}/oauth-config`, {
      headers: authHeaders,
    });
    expect(cfgRes.status()).toBe(200);
    const cfg = (await cfgRes.json()) as {
      has_client_secret: boolean;
      configured: boolean;
      source: string;
    };
    expect(cfg.has_client_secret).toBe(true);
    expect(cfg.configured).toBe(true);
    expect(cfg.source).toBe('db');
    expect(JSON.stringify(cfg)).not.toContain('e2e-sp-super-secret');

    // Vérifier que /authorize construit bien l'URL du provider avec un state signé
    const authorizeRes = await request.get(`/api/v1/services/${customSlug}/authorize`, {
      headers: authHeaders,
    });
    expect(authorizeRes.status()).toBe(200);
    const authorizeBody = (await authorizeRes.json()) as {
      authorization_url: string;
      state: string;
    };
    expect(authorizeBody.authorization_url).toContain('https://accounts.spotify.com/authorize');
    expect(authorizeBody.state).toBeTruthy();

    // 2. Connecter Discord via le formulaire Clés API
    await page.getByRole('button', { name: /^(Fermer|Close)$/i }).click();
    const discordCard = page.locator('article.catalog-card', { hasText: /Discord/i });
    await discordCard.getByRole('button', { name: /(Clés API|API keys)/i }).click();

    await page
      .locator('#discord-webhook-url')
      .fill('https://discord.com/api/webhooks/123456789012345678/e2e_fake_webhook_token');
    await page.locator('section.panel-card form button[type="submit"]').click();
    await expect(page.locator('section.panel-card .status-badge.is-success')).toBeVisible();

    // Vérifier statut connecté côté API, puis déconnecter
    const listRes = await request.get('/api/v1/services', { headers: authHeaders });
    expect(listRes.status()).toBe(200);
    const services = (await listRes.json()) as Array<{ service: string; connected: boolean }>;
    expect(services.find((s) => s.service === 'discord')?.connected).toBe(true);

    const delRes = await request.delete('/api/v1/services/discord', { headers: authHeaders });
    expect(delRes.status()).toBe(200);
  });
});
