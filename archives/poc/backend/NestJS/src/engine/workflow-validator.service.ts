import { Injectable, BadRequestException } from '@nestjs/common';
import { ServiceRegistry } from '../services-registry/registry.service';
import { InterpolatorService } from './interpolator.service';
import { WorkflowDefinition, WorkflowReactionNode } from './models/workflow.model';

export interface ValidationReport {
  valid: boolean;
  errors: string[];
}

@Injectable()
export class WorkflowValidatorService {
  constructor(
    private readonly registry: ServiceRegistry,
    private readonly interpolator: InterpolatorService,
  ) {}

  /**
   * Valide la structure complète du workflow avant enregistrement :
   * 1. Définition du trigger et existence du service/action
   * 2. Unicité des identifiants de nœuds
   * 3. Max 1 condition non-imbriquée avec 2 branches terminales sans fusion
   * 4. Validation statique des clés d'interpolation (toute variable {{ node.key }} doit correspondre à une sortie déclarée)
   */
  validate(workflow: WorkflowDefinition): ValidationReport {
    const errors: string[] = [];
    const availableScopes = new Map<string, Set<string>>();
    const seenNodeIds = new Set<string>();

    // 1. Validation du Trigger
    if (!workflow.trigger) {
      errors.push('Le workflow doit obligatoirement comporter un trigger initial.');
    } else {
      const action = this.registry.findAction(workflow.trigger.service, workflow.trigger.action);
      if (!action) {
        errors.push(
          `Trigger invalide : Action '${workflow.trigger.action}' introuvable pour le service '${workflow.trigger.service}'.`,
        );
      } else {
        const triggerOutputs = new Set<string>(action.outputs.map((o) => o.key));
        availableScopes.set('trigger', triggerOutputs);
      }
    }

    // Fonction interne pour valider un nœud de réaction
    const validateReaction = (node: WorkflowReactionNode, branchName: string) => {
      if (!node.id) {
        errors.push(`Un nœud dans ${branchName} n'a pas d'identifiant 'id'.`);
        return;
      }

      if (seenNodeIds.has(node.id) || node.id === 'trigger') {
        errors.push(`Identifiant de nœud en double : '${node.id}'. Chaque nœud doit avoir un id unique.`);
      }
      seenNodeIds.add(node.id);

      const reaction = this.registry.findReaction(node.service, node.reaction);
      if (!reaction) {
        errors.push(
          `Nœud '${node.id}' : Réaction '${node.reaction}' introuvable dans le service '${node.service}'.`,
        );
      } else {
        // Enregistrer les sorties possibles de cette réaction si elle en produit
        const outputs = new Set<string>((reaction.outputs || []).map((o) => o.key));
        availableScopes.set(node.id, outputs);
      }

      // Valider les variables utilisées dans les paramètres du nœud
      const stringifiedParams = JSON.stringify(node.parameters || {});
      const vars = this.interpolator.extractVariables(stringifiedParams);

      for (const v of vars) {
        const scopeKeys = availableScopes.get(v.scope);
        if (!scopeKeys) {
          errors.push(
            `Nœud '${node.id}' : Référence à une portée inconnue '${v.scope}' dans '${v.raw}'. Seules les sorties des étapes antérieures sont autorisées.`,
          );
        } else if (!scopeKeys.has(v.key)) {
          errors.push(
            `Nœud '${node.id}' : La clé '${v.key}' n'est pas déclarée par la source '${v.scope}'. Clés disponibles : [${Array.from(scopeKeys).join(', ')}].`,
          );
        }
      }
    };

    // 2. Validation des réactions linéaires
    if (workflow.linear_reactions) {
      for (const node of workflow.linear_reactions) {
        validateReaction(node, 'la chaîne linéaire');
      }
    }

    // 3. Validation de la condition et des branches terminales
    if (workflow.condition_node) {
      const cond = workflow.condition_node;
      if (seenNodeIds.has(cond.id)) {
        errors.push(`Identifiant de condition en double : '${cond.id}'.`);
      }
      seenNodeIds.add(cond.id);

      if (!cond.condition || !cond.condition.operator || !cond.condition.left_operand) {
        errors.push(`La condition '${cond.id}' est incomplète (opérateur ou opérande manquant).`);
      } else {
        // Valider l'interpolation dans la condition
        const condVars = this.interpolator.extractVariables(cond.condition.left_operand);
        for (const v of condVars) {
          const scopeKeys = availableScopes.get(v.scope);
          if (!scopeKeys || !scopeKeys.has(v.key)) {
            errors.push(
              `Condition '${cond.id}' : Référence à une variable non déclarée '${v.raw}'.`,
            );
          }
        }
      }

      // Valider la branche THEN
      if (!cond.then_reactions || cond.then_reactions.length === 0) {
        errors.push(`La condition '${cond.id}' doit comporter au moins une réaction dans la branche 'then_reactions'.`);
      } else {
        for (const node of cond.then_reactions) {
          validateReaction(node, "la branche 'then_reactions'");
        }
      }

      // Valider la branche ELSE (si définie)
      if (cond.else_reactions) {
        for (const node of cond.else_reactions) {
          validateReaction(node, "la branche 'else_reactions'");
        }
      }
    }

    return {
      valid: errors.length === 0,
      errors,
    };
  }

  assertValid(workflow: WorkflowDefinition): void {
    const report = this.validate(workflow);
    if (!report.valid) {
      throw new BadRequestException({
        message: 'Validation structurelle du workflow échouée',
        errors: report.errors,
      });
    }
  }
}
