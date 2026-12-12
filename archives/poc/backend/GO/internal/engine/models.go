package engine

// ConditionOperator définit les opérateurs supportés pour l'évaluation déterministe d'une condition.
type ConditionOperator string

const (
	OpEquals      ConditionOperator = "equals"
	OpNotEquals   ConditionOperator = "not_equals"
	OpContains    ConditionOperator = "contains"
	OpNotContains ConditionOperator = "not_contains"
	OpGreaterThan ConditionOperator = "greater_than"
	OpLessThan    ConditionOperator = "less_than"
	OpIsEmpty     ConditionOperator = "is_empty"
	OpIsNotEmpty  ConditionOperator = "is_not_empty"
)

// WorkflowCondition représente une condition comparant un opérande gauche interpolé à une valeur cible.
type WorkflowCondition struct {
	LeftOperand  string            `json:"left_operand" binding:"required" example:"{{ trigger.subject }}"`
	Operator     ConditionOperator `json:"operator" binding:"required" example:"contains"`
	RightOperand any               `json:"right_operand,omitempty"`
}

// WorkflowReactionNode représente une étape d'exécution (REAction) dans un workflow.
type WorkflowReactionNode struct {
	ID         string         `json:"id" binding:"required" example:"node_1"`
	Service    string         `json:"service" binding:"required" example:"discord"`
	Reaction   string         `json:"reaction" binding:"required" example:"send_channel_message"`
	Parameters map[string]any `json:"parameters" binding:"required"`
}

// WorkflowConditionNode représente un embranchement conditionnel terminal (max 1 par workflow).
type WorkflowConditionNode struct {
	ID            string                 `json:"id" binding:"required" example:"cond_1"`
	Condition     WorkflowCondition      `json:"condition" binding:"required"`
	ThenReactions []WorkflowReactionNode `json:"then_reactions" binding:"required"`
	ElseReactions []WorkflowReactionNode `json:"else_reactions,omitempty"`
}

// WorkflowTrigger représente le déclencheur initial d'un workflow.
type WorkflowTrigger struct {
	ID         string         `json:"id" binding:"required" example:"trigger"`
	Service    string         `json:"service" binding:"required" example:"google"`
	Action     string         `json:"action" binding:"required" example:"new_email_received"`
	Parameters map[string]any `json:"parameters,omitempty"`
}

// WorkflowDefinition décrit la structure complète d'un workflow AREA.
type WorkflowDefinition struct {
	ID              string                 `json:"id,omitempty" example:"demo-workflow-4-reactions"`
	Name            string                 `json:"name" binding:"required" example:"Alerte E-mail & Dispatch"`
	Description     string                 `json:"description,omitempty"`
	Trigger         *WorkflowTrigger       `json:"trigger" binding:"required"`
	LinearReactions []WorkflowReactionNode `json:"linear_reactions,omitempty"`
	ConditionNode   *WorkflowConditionNode `json:"condition_node,omitempty"`
}

// StepExecutionResult contient le résultat d'exécution d'une réaction.
type StepExecutionResult struct {
	NodeID            string         `json:"node_id"`
	Service           string         `json:"service"`
	ActionOrReaction  string         `json:"action_or_reaction"`
	Success           bool           `json:"success"`
	InputResolved     map[string]any `json:"input_resolved"`
	Output            map[string]any `json:"output,omitempty"`
	Error             string         `json:"error,omitempty"`
}

// ConditionEvaluatedInfo résume l'évaluation du nœud conditionnel.
type ConditionEvaluatedInfo struct {
	Condition    WorkflowCondition `json:"condition"`
	ResolvedLeft any               `json:"resolved_left"`
	Result       bool              `json:"result"`
}

// WorkflowExecutionResult représente le rapport complet d'exécution d'un workflow.
type WorkflowExecutionResult struct {
	WorkflowName       string                  `json:"workflow_name"`
	Success            bool                    `json:"success"`
	TriggeredAt        string                  `json:"triggered_at"`
	TotalStepsExecuted int                     `json:"total_steps_executed"`
	ConditionEvaluated *ConditionEvaluatedInfo `json:"condition_evaluated,omitempty"`
	Steps              []StepExecutionResult   `json:"steps"`
	Logs               []string                `json:"logs"`
}
