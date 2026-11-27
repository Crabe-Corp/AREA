import { ServiceRegistry } from '../services-registry/registry.service';
import { InterpolatorService } from './interpolator.service';
import { WorkflowDefinition } from './models/workflow.model';
import { WorkflowEngineService } from './workflow-engine.service';
import { WorkflowValidatorService } from './workflow-validator.service';

describe('WorkflowEngineService (Hypothèse Moteur & Démo ≥ 4 REActions)', () => {
  let engine: WorkflowEngineService;
  let validator: WorkflowValidatorService;
  let interpolator: InterpolatorService;
  let registry: ServiceRegistry;

  beforeEach(() => {
    registry = new ServiceRegistry();
    interpolator = new InterpolatorService();
    validator = new WorkflowValidatorService(registry, interpolator);
    engine = new WorkflowEngineService(validator, interpolator);
  });

  it('devrait exécuter un workflow avec condition TRUE et au moins 4 REActions', async () => {
    // Workflow démo répondant aux exigences du sujet :
    // 1 Trigger + 1 Condition + ≥ 4 REActions au total
    const workflow: WorkflowDefinition = {
      name: 'Workflow Démo ≥ 4 REActions',
      trigger: {
        id: 'trigger',
        service: 'google',
        action: 'new_email_received',
      },
      linear_reactions: [
        {
          id: 'step_1_discord',
          service: 'discord',
          reaction: 'send_channel_message',
          parameters: {
            channel_id: 'ops-feed',
            content: 'Nouveau message de {{ trigger.from }}',
          },
        },
      ],
      condition_node: {
        id: 'cond_urgent',
        condition: {
          left_operand: '{{ trigger.subject }}',
          operator: 'contains',
          right_operand: 'Urgent',
        },
        then_reactions: [
          {
            id: 'step_2_teams',
            service: 'microsoft',
            reaction: 'send_teams_message',
            parameters: {
              webhook_url: 'https://msteams.webhook',
              message: 'Alerte immédiate pour : {{ trigger.subject }}',
            },
          },
          {
            id: 'step_3_calendar',
            service: 'google',
            reaction: 'create_calendar_event',
            parameters: {
              title: 'Revue de crise : {{ trigger.subject }}',
              start_time: '2026-11-23T19:00:00Z',
            },
          },
          {
            id: 'step_4_notion',
            service: 'notion',
            reaction: 'create_page',
            parameters: {
              parent_id: 'db-12345',
              title: 'Tâche prioritaire : {{ trigger.subject }}',
            },
          },
        ],
        else_reactions: [
          {
            id: 'step_fallback_discord',
            service: 'discord',
            reaction: 'send_channel_message',
            parameters: {
              channel_id: 'daily-logs',
              content: 'E-mail standard archivé.',
            },
          },
        ],
      },
    };

    // Déclenchement avec sujet contenant 'Urgent'
    const triggerPayload = {
      from: 'cto@company.com',
      subject: 'Urgent: Serveur en surchauffe',
      body: 'Intervention requise immédiatement.',
    };

    const result = await engine.execute(workflow, triggerPayload);

    expect(result.success).toBe(true);
    // 1 linéaire + 3 dans THEN = 4 REActions exécutées au total !
    expect(result.total_steps_executed).toBe(4);
    expect(result.condition_evaluated?.result).toBe(true);

    // Vérification des paramètres interpolés
    const step1 = result.steps.find((s) => s.node_id === 'step_1_discord');
    expect(step1?.input_resolved.content).toBe('Nouveau message de cto@company.com');

    const step2 = result.steps.find((s) => s.node_id === 'step_2_teams');
    expect(step2?.input_resolved.message).toBe('Alerte immédiate pour : Urgent: Serveur en surchauffe');

    const step3 = result.steps.find((s) => s.node_id === 'step_3_calendar');
    expect(step3?.input_resolved.title).toBe('Revue de crise : Urgent: Serveur en surchauffe');

    const step4 = result.steps.find((s) => s.node_id === 'step_4_notion');
    expect(step4?.input_resolved.title).toBe('Tâche prioritaire : Urgent: Serveur en surchauffe');
  });

  it('devrait emprunter la branche ELSE quand la condition est fausse', async () => {
    const workflow: WorkflowDefinition = {
      name: 'Workflow Branching Test',
      trigger: {
        id: 'trigger',
        service: 'google',
        action: 'new_email_received',
      },
      condition_node: {
        id: 'cond_urgent',
        condition: {
          left_operand: '{{ trigger.subject }}',
          operator: 'contains',
          right_operand: 'Urgent',
        },
        then_reactions: [
          {
            id: 'node_then',
            service: 'discord',
            reaction: 'send_channel_message',
            parameters: { channel_id: 'urgent', content: 'Urgent' },
          },
        ],
        else_reactions: [
          {
            id: 'node_else',
            service: 'discord',
            reaction: 'send_channel_message',
            parameters: { channel_id: 'standard', content: 'Standard: {{ trigger.subject }}' },
          },
        ],
      },
    };

    const triggerPayload = {
      from: 'newsletter@news.com',
      subject: 'Newsletter mensuelle Novembre',
      body: 'Voici le résumé...',
    };

    const result = await engine.execute(workflow, triggerPayload);

    expect(result.success).toBe(true);
    expect(result.condition_evaluated?.result).toBe(false);
    expect(result.total_steps_executed).toBe(1);
    expect(result.steps[0].node_id).toBe('node_else');
    expect(result.steps[0].input_resolved.content).toBe('Standard: Newsletter mensuelle Novembre');
  });
});
