import { expect, test } from '@playwright/test';

test.describe('1. Endpoints système (Discovery, Health, OpenAPI)', () => {
  test('GET /about.json renvoie le catalogue AREA valide', async ({ request }) => {
    const res = await request.get('/about.json');
    expect(res.status()).toBe(200);

    const body = (await res.json()) as {
      client: { host: string };
      server: { current_time: number; services: Array<{ name: string }> };
    };
    expect(body.client.host).toBeTruthy();
    expect(typeof body.server.current_time).toBe('number');

    const serviceNames = body.server.services.map((s) => s.name);
    expect(serviceNames).toEqual(expect.arrayContaining(['github', 'discord', 'schedule']));
  });

  test('GET /health répond en < 1s avec statut ok', async ({ request }) => {
    const start = Date.now();
    const res = await request.get('/health');
    const elapsedMs = Date.now() - start;

    expect(res.status()).toBe(200);
    expect(elapsedMs).toBeLessThan(1000);

    const body = (await res.json()) as { status: string; checks: Record<string, string> };
    expect(body.status).toBe('ok');
    expect(body.checks.api).toBe('ok');
  });

  test('OpenAPI v3 (/openapi.json et /docs) expose les routes MVP', async ({ request }) => {
    const docsRes = await request.get('/docs');
    expect(docsRes.status()).toBe(200);

    const specRes = await request.get('/openapi.json');
    expect(specRes.status()).toBe(200);

    const spec = (await specRes.json()) as {
      openapi: string;
      paths: Record<string, unknown>;
    };
    expect(spec.openapi).toMatch(/^3\./);
    expect(spec.paths).toHaveProperty('/api/v1/auth/login');
    expect(spec.paths).toHaveProperty('/api/v1/services');
    expect(spec.paths).toHaveProperty('/api/v1/workflows');
  });
});
