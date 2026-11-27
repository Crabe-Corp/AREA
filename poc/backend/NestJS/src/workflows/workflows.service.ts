import { Injectable, NotFoundException } from '@nestjs/common';
import { WorkflowEngineService } from '../engine/workflow-engine.service';
import { WorkflowValidatorService } from '../engine/workflow-validator.service';
import { WorkflowDefinition, WorkflowExecutionResult } from '../engine/models/workflow.model';

@Injectable()
export class WorkflowsService {
  private readonly workflows = new Map<string, WorkflowDefinition>();

  constructor(
    private readonly validator: WorkflowValidatorService,
    private readonly engine: WorkflowEngineService,
  ) {
    this.createPreloadedDemoWorkflow();
  }

  saveWorkflow(workflow: WorkflowDefinition): { id: string; message: string; workflow: WorkflowDefinition } {
    this.validator.assertValid(workflow);
    const id = workflow.id || `wf_${Date.now()}`;
    const saved = { ...workflow, id };
    this.workflows.set(id, saved);
    return {
      id,
      message: 'Workflow validé et enregistré avec succès.',
      workflow: saved,
    };
  }

  getWorkflow(id: string): WorkflowDefinition {
    const wf = this.workflows.get(id);
    if (!wf) {
      throw new NotFoundException(`Workflow '${id}' introuvable.`);
    }
    return wf;
  }

  getAllWorkflows(): WorkflowDefinition[] {
    return Array.from(this.workflows.values());
  }

  async runWorkflow(id: string, payload: Record<string, any>): Promise<WorkflowExecutionResult> {
    const wf = this.getWorkflow(id);
    return this.engine.execute(wf, payload);
  }

  private createPreloadedDemoWorkflow(): void {
    // Démo conforme au sujet : 1 Trigger + 1 Condition + ≥ 4 REActions
    const demoWorkflow: WorkflowDefinition = {
      id: 'demo-workflow-4-reactions',
      name: 'Alerte E-mail & Dispatch Multi-Services (≥ 4 REActions)',
      description: 'Déclencheur Gmail -> Si contient "Urgent" -> Discord + Teams + Calendar + Notion',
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
            channel_id: 'general-alerts',
            content: 'Nouveau message reçu de {{ trigger.from }} : "{{ trigger.subject }}"',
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
            id: 'node_2_teams',
            service: 'microsoft',
            reaction: 'send_teams_message',
            parameters: {
              webhook_url: 'https://outlook.office.com/webhook/urgent',
              message: '🚨 ALERTE URGENTE : {{ trigger.subject }} par {{ trigger.from }}',
            },
          },
          {
            id: 'node_3_calendar',
            service: 'google',
            reaction: 'create_calendar_event',
            parameters: {
              title: 'Revue urgente : {{ trigger.subject }}',
              start_time: '2026-11-23T18:00:00Z',
            },
          },
          {
            id: 'node_4_notion',
            service: 'notion',
            reaction: 'create_page',
            parameters: {
              parent_id: '421e0947-4cd7-8107-9894-c71fd85d697f',
              title: 'Action Requise : {{ trigger.subject }}',
            },
          },
        ],
        else_reactions: [
          {
            id: 'node_else_discord',
            service: 'discord',
            reaction: 'send_channel_message',
            parameters: {
              channel_id: 'daily-digest',
              content: 'Message standard archivé : {{ trigger.subject }}',
            },
          },
        ],
      },
    };

    this.workflows.set(demoWorkflow.id!, demoWorkflow);
  }
}
