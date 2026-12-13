export type ConditionOperator =
  | 'equals'
  | 'not_equals'
  | 'contains'
  | 'not_contains'
  | 'greater_than'
  | 'less_than'
  | 'is_empty'
  | 'is_not_empty';

export interface WorkflowCondition {
  left_operand: string; // Ex: "{{ trigger.subject }}"
  operator: ConditionOperator;
  right_operand?: any; // Ex: "Urgent"
}

export interface WorkflowReactionNode {
  id: string; // Ex: "node_1"
  service: string; // Ex: "discord"
  reaction: string; // Ex: "send_channel_message"
  parameters: Record<string, any>; // Ex: { channel_id: "123", content: "Nouveau mail de {{ trigger.from }}" }
}

export interface WorkflowConditionNode {
  id: string; // Ex: "cond_1"
  condition: WorkflowCondition;
  then_reactions: WorkflowReactionNode[]; // Branche IF TRUE (terminale)
  else_reactions?: WorkflowReactionNode[]; // Branche IF FALSE (terminale)
}

export interface WorkflowTrigger {
  id: 'trigger';
  service: string; // Ex: "google"
  action: string; // Ex: "new_email_received"
  parameters?: Record<string, any>;
}

export interface WorkflowDefinition {
  id?: string;
  name: string;
  description?: string;
  trigger: WorkflowTrigger;
  // Chaîne linéaire de réactions exécutées avant l'éventuelle condition
  linear_reactions?: WorkflowReactionNode[];
  // Au maximum 1 nœud conditionnel non imbriqué avec 2 branches terminales sans fusion
  condition_node?: WorkflowConditionNode;
}

export interface StepExecutionResult {
  node_id: string;
  service: string;
  action_or_reaction: string;
  success: boolean;
  input_resolved: Record<string, any>;
  output?: Record<string, any>;
  error?: string;
}

export interface WorkflowExecutionResult {
  workflow_name: string;
  success: boolean;
  triggered_at: string;
  total_steps_executed: number;
  condition_evaluated?: {
    condition: WorkflowCondition;
    resolved_left: any;
    result: boolean;
  };
  steps: StepExecutionResult[];
  logs: string[];
}
