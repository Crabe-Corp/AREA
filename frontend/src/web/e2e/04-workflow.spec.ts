import { expect, test } from '@playwright/test';
import { ensureAuthenticatedSession } from './helpers';

test.describe('4. Workflow E2E (1 Trigger + 1 Condition + 2 REActions + Dry-Run)', () => {
  test('crée une AREA complète, exécute un dry-run et vérifie son affichage dans /routines', async ({
    page,
    request,
  }) => {
    const { accessToken } = await ensureAuthenticatedSession(page, request);
    const authHeaders = { Authorization: `Bearer ${accessToken}` };
    const workflowName = `E2E PR Guard ${Date.now()}`;

    const workflowPayload = {
      name: workflowName,
      description: 'Workflow E2E Playwright (1 trigger, 1 condition, 2 reactions)',
      trigger: {
        service: 'github',
        action: 'pull_request_opened',
        config: { owner: 'Crabe-Corp', repo: 'AREA' },
      },
      condition: {
        field: 'trigger.branch',
        operator: 'eq',
        value: 'main',
      },
      reactions: [
        {
          service: 'github',
          reaction: 'create_issue',
          config: {
            owner: 'Crabe-Corp',
            repo: 'AREA',
            title: 'Review PR: {{trigger.title}}',
          },
        },
        {
          service: 'discord',
          reaction: 'send_message',
          config: {
            content: 'Nouvelle PR sur main : {{trigger.title}}',
          },
        },
      ],
    };

    // 1a. Sans services connectés, activer directement (enabled: true) doit être bloqué par Preflight (422)
    const blockedRes = await request.post('/api/v1/workflows', {
      headers: authHeaders,
      data: { ...workflowPayload, enabled: true },
    });
    expect(blockedRes.status()).toBe(422);

    // 1b. En mode brouillon (enabled: false), la validation statique passe et l'AREA est créée (201)
    const createRes = await request.post('/api/v1/workflows', {
      headers: authHeaders,
      data: { ...workflowPayload, enabled: false },
    });
    expect(createRes.status()).toBe(201);
    const created = (await createRes.json()) as { id: string; name: string };
    expect(created.name).toBe(workflowName);

    try {
      // 2. Exécuter un Dry-Run (vérifie validation + interpolation + condition + 2 réactions)
      const dryRunRes = await request.post(`/api/v1/workflows/${created.id}/dry-run`, {
        headers: authHeaders,
        data: {},
      });
      expect(dryRunRes.status()).toBe(200);
      const dryRun = (await dryRunRes.json()) as { status: string; steps_count: number };
      expect(dryRun.status).toBe('success');
      expect(dryRun.steps_count).toBeGreaterThanOrEqual(2);

      // 3. Vérifier dans l'UI (/routines) que la routine est bien affichée
      await page.goto('/routines');
      await expect(page.getByText(workflowName)).toBeVisible();
    } finally {
      // Nettoyage
      await request.delete(`/api/v1/workflows/${created.id}`, { headers: authHeaders });
    }
  });
});
