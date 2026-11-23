import { Injectable, Logger } from '@nestjs/common';
import { InterpolatorService } from './interpolator.service';
import {
  ConditionOperator,
  StepExecutionResult,
  WorkflowCondition,
  WorkflowDefinition,
  WorkflowExecutionResult,
  WorkflowReactionNode,
} from './models/workflow.model';
import { WorkflowValidatorService } from './workflow-validator.service';

@Injectable()
export class WorkflowEngineService {
  private readonly logger = new Logger(WorkflowEngineService.name);

  constructor(
    private readonly validator: WorkflowValidatorService,
    private readonly interpolator: InterpolatorService,
  ) {}

  /**
   * Exécute un workflow de bout en bout avec les données initiales du trigger
   */
  async execute(
    workflow: WorkflowDefinition,
    triggerPayload: Record<string, any>,
  ): Promise<WorkflowExecutionResult> {
    // 1. Validation structurelle préalable
    this.validator.assertValid(workflow);

    const triggeredAt = new Date().toISOString();
    const logs: string[] = [];
    const steps: StepExecutionResult[] = [];

    // Le contexte contient les données du trigger et les sorties des nœuds précédents
    const context: Record<string, Record<string, any>> = {
      trigger: { ...triggerPayload },
    };

    logs.push(`[${triggeredAt}] Démarrage du workflow '${workflow.name}'`);
    logs.push(`Payload initial reçu pour le trigger : ${JSON.stringify(triggerPayload)}`);

    // 2. Exécution de la chaîne linéaire
    if (workflow.linear_reactions && workflow.linear_reactions.length > 0) {
      for (const node of workflow.linear_reactions) {
        const stepResult = await this.executeReactionNode(node, context, logs);
        steps.push(stepResult);
      }
    }

    // 3. Évaluation du nœud conditionnel (si présent)
    let conditionEvalInfo: WorkflowExecutionResult['condition_evaluated'] | undefined;

    if (workflow.condition_node) {
      const condNode = workflow.condition_node;
      const condResult = this.evaluateCondition(condNode.condition, context, logs);

      conditionEvalInfo = {
        condition: condNode.condition,
        resolved_left: condResult.resolvedLeft,
        result: condResult.result,
      };

      if (condResult.result) {
        logs.push(`Condition '${condNode.id}' VRAIE -> Exécution de la branche THEN (${condNode.then_reactions.length} réaction(s))`);
        for (const node of condNode.then_reactions) {
          const stepResult = await this.executeReactionNode(node, context, logs);
          steps.push(stepResult);
        }
      } else {
        const elseCount = condNode.else_reactions ? condNode.else_reactions.length : 0;
        logs.push(`Condition '${condNode.id}' FAUSSE -> Exécution de la branche ELSE (${elseCount} réaction(s))`);
        if (condNode.else_reactions) {
          for (const node of condNode.else_reactions) {
            const stepResult = await this.executeReactionNode(node, context, logs);
            steps.push(stepResult);
          }
        }
      }
    }

    logs.push(`[${new Date().toISOString()}] Workflow '${workflow.name}' terminé avec succès (${steps.length} réaction(s) exécutée(s)).`);

    return {
      workflow_name: workflow.name,
      success: true,
      triggered_at: triggeredAt,
      total_steps_executed: steps.length,
      condition_evaluated: conditionEvalInfo,
      steps,
      logs,
    };
  }

  /**
   * Évalue une condition de manière strictement déterministe (aucun eval)
   */
  evaluateCondition(
    cond: WorkflowCondition,
    context: Record<string, Record<string, any>>,
    logs: string[],
  ): { resolvedLeft: any; result: boolean } {
    const resolvedLeft = this.interpolator.interpolateString(cond.left_operand, context, true);
    const right = cond.right_operand;
    let result = false;

    switch (cond.operator) {
      case 'equals':
        result = String(resolvedLeft).trim().toLowerCase() === String(right).trim().toLowerCase();
        break;
      case 'not_equals':
        result = String(resolvedLeft).trim().toLowerCase() !== String(right).trim().toLowerCase();
        break;
      case 'contains':
        result = String(resolvedLeft).toLowerCase().includes(String(right).toLowerCase());
        break;
      case 'not_contains':
        result = !String(resolvedLeft).toLowerCase().includes(String(right).toLowerCase());
        break;
      case 'greater_than':
        result = Number(resolvedLeft) > Number(right);
        break;
      case 'less_than':
        result = Number(resolvedLeft) < Number(right);
        break;
      case 'is_empty':
        result = resolvedLeft === '' || resolvedLeft === null || resolvedLeft === undefined;
        break;
      case 'is_not_empty':
        result = resolvedLeft !== '' && resolvedLeft !== null && resolvedLeft !== undefined;
        break;
      default:
        throw new Error(`Opérateur inconnu : ${(cond as any).operator}`);
    }

    logs.push(
      `Évaluation condition : '${cond.left_operand}' ("${resolvedLeft}") ${cond.operator} "${right ?? ''}" => ${result}`,
    );

    return { resolvedLeft, result };
  }

  /**
   * Exécute un nœud de réaction unitaire en simulant l'appel vers le service tiers
   */
  private async executeReactionNode(
    node: WorkflowReactionNode,
    context: Record<string, Record<string, any>>,
    logs: string[],
  ): Promise<StepExecutionResult> {
    // Résolution sécurisée des paramètres
    const resolvedParams = this.interpolator.interpolateObject(node.parameters, context, true);

    logs.push(
      `Exécution [${node.id}] -> ${node.service}.${node.reaction} avec params: ${JSON.stringify(resolvedParams)}`,
    );

    // Simulation du résultat de l'exécution
    const simulatedOutput: Record<string, any> = {
      timestamp: new Date().toISOString(),
      delivered: true,
    };

    // Si la réaction produit des données exploitables (ex: un id généré)
    if (node.reaction === 'create_calendar_event') {
      simulatedOutput['event_id'] = `evt_${Date.now()}`;
    }

    // Mise à jour du contexte pour les nœuds suivants
    context[node.id] = simulatedOutput;

    return {
      node_id: node.id,
      service: node.service,
      action_or_reaction: node.reaction,
      success: true,
      input_resolved: resolvedParams,
      output: simulatedOutput,
    };
  }
}
