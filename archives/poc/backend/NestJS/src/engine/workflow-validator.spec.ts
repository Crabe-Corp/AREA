import { BadRequestException } from '@nestjs/common';
import { ServiceRegistry } from '../services-registry/registry.service';
import { InterpolatorService } from './interpolator.service';
import { WorkflowDefinition } from './models/workflow.model';
import { WorkflowValidatorService } from './workflow-validator.service';

describe('WorkflowValidatorService (Hypothèse Validation Structurelle)', () => {
  let validator: WorkflowValidatorService;
  let registry: ServiceRegistry;
  let interpolator: InterpolatorService;

  beforeEach(() => {
    registry = new ServiceRegistry();
    interpolator = new InterpolatorService();
    validator = new WorkflowValidatorService(registry, interpolator);
  });

  it('devrait rejeter un workflow sans trigger', () => {
    const invalidWf: any = {
      name: 'No Trigger Workflow',
    };

    const report = validator.validate(invalidWf);
    expect(report.valid).toBe(false);
    expect(report.errors[0]).toContain('trigger initial');
  });

  it('devrait rejeter un trigger avec service ou action inexistante', () => {
    const invalidWf: WorkflowDefinition = {
      name: 'Unknown Service Workflow',
      trigger: {
        id: 'trigger',
        service: 'fake_service',
        action: 'fake_action',
      },
    };

    const report = validator.validate(invalidWf);
    expect(report.valid).toBe(false);
    expect(report.errors[0]).toContain("introuvable pour le service 'fake_service'");
  });

  it('devrait rejeter une référence à une variable non déclarée dans les paramètres de réaction', () => {
    const invalidWf: WorkflowDefinition = {
      name: 'Invalid Variable Ref',
      trigger: {
        id: 'trigger',
        service: 'google',
        action: 'new_email_received', // Sorties déclarées: from, subject, body
      },
      linear_reactions: [
        {
          id: 'node_1',
          service: 'discord',
          reaction: 'send_channel_message',
          parameters: {
            channel_id: '123',
            // 'undeclared_key' n'existe pas dans le trigger Google !
            content: 'Message: {{ trigger.undeclared_key }}',
          },
        },
      ],
    };

    const report = validator.validate(invalidWf);
    expect(report.valid).toBe(false);
    expect(report.errors.some((e) => e.includes("La clé 'undeclared_key' n'est pas déclarée"))).toBe(
      true,
    );
  });

  it('devrait accepter un workflow valide avec trigger, réactions et condition terminale', () => {
    const validWf: WorkflowDefinition = {
      name: 'Valid Workflow',
      trigger: {
        id: 'trigger',
        service: 'google',
        action: 'new_email_received',
      },
      linear_reactions: [
        {
          id: 'node_1',
          service: 'discord',
          reaction: 'send_channel_message',
          parameters: {
            channel_id: 'general',
            content: 'Email reçu de {{ trigger.from }} avec objet {{ trigger.subject }}',
          },
        },
      ],
      condition_node: {
        id: 'cond_1',
        condition: {
          left_operand: '{{ trigger.subject }}',
          operator: 'contains',
          right_operand: 'Urgent',
        },
        then_reactions: [
          {
            id: 'node_then_teams',
            service: 'microsoft',
            reaction: 'send_teams_message',
            parameters: {
              webhook_url: 'https://webhook.teams',
              message: 'Alerte: {{ trigger.subject }}',
            },
          },
        ],
        else_reactions: [
          {
            id: 'node_else_discord',
            service: 'discord',
            reaction: 'send_channel_message',
            parameters: {
              channel_id: 'archive',
              content: 'Archive: {{ trigger.subject }}',
            },
          },
        ],
      },
    };

    const report = validator.validate(validWf);
    expect(report.valid).toBe(true);
    expect(report.errors).toHaveLength(0);
  });
});
