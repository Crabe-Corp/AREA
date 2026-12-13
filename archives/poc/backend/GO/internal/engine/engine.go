package engine

import (
	"encoding/json"
	"fmt"
	"strconv"
	"strings"
	"time"
)

// WorkflowEngineService exécute un workflow de bout en bout avec contexte partagé.
type WorkflowEngineService struct {
	validator    *WorkflowValidatorService
	interpolator *InterpolatorService
}

// NewWorkflowEngineService instancie WorkflowEngineService.
func NewWorkflowEngineService(validator *WorkflowValidatorService, interp *InterpolatorService) *WorkflowEngineService {
	return &WorkflowEngineService{
		validator:    validator,
		interpolator: interp,
	}
}

// Execute exécute un workflow avec le payload initial du trigger.
func (e *WorkflowEngineService) Execute(
	wf WorkflowDefinition,
	triggerPayload map[string]any,
) (*WorkflowExecutionResult, error) {
	if err := e.validator.AssertValid(wf); err != nil {
		return nil, err
	}

	triggeredAt := time.Now().UTC().Format(time.RFC3339)
	logs := []string{}
	steps := []StepExecutionResult{}

	triggerCopy := make(map[string]any, len(triggerPayload))
	for k, v := range triggerPayload {
		triggerCopy[k] = v
	}
	context := map[string]map[string]any{
		"trigger": triggerCopy,
	}

	payloadJSON, _ := json.Marshal(triggerPayload)
	logs = append(logs, fmt.Sprintf("[%s] Démarrage du workflow '%s'", triggeredAt, wf.Name))
	logs = append(logs, fmt.Sprintf("Payload initial reçu pour le trigger : %s", string(payloadJSON)))

	// Exécution de la chaîne linéaire
	for _, node := range wf.LinearReactions {
		step, err := e.executeReactionNode(node, context, &logs)
		if err != nil {
			return nil, err
		}
		steps = append(steps, step)
	}

	// Évaluation du nœud conditionnel (si présent)
	var condEvalInfo *ConditionEvaluatedInfo
	if wf.ConditionNode != nil {
		condNode := wf.ConditionNode
		resolvedLeft, condResult, err := e.EvaluateCondition(condNode.Condition, context, &logs)
		if err != nil {
			return nil, err
		}

		condEvalInfo = &ConditionEvaluatedInfo{
			Condition:    condNode.Condition,
			ResolvedLeft: resolvedLeft,
			Result:       condResult,
		}

		if condResult {
			logs = append(logs, fmt.Sprintf(
				"Condition '%s' VRAIE -> Exécution de la branche THEN (%d réaction(s))",
				condNode.ID, len(condNode.ThenReactions),
			))
			for _, node := range condNode.ThenReactions {
				step, err := e.executeReactionNode(node, context, &logs)
				if err != nil {
					return nil, err
				}
				steps = append(steps, step)
			}
		} else {
			logs = append(logs, fmt.Sprintf(
				"Condition '%s' FAUSSE -> Exécution de la branche ELSE (%d réaction(s))",
				condNode.ID, len(condNode.ElseReactions),
			))
			for _, node := range condNode.ElseReactions {
				step, err := e.executeReactionNode(node, context, &logs)
				if err != nil {
					return nil, err
				}
				steps = append(steps, step)
			}
		}
	}

	logs = append(logs, fmt.Sprintf(
		"[%s] Workflow '%s' terminé avec succès (%d réaction(s) exécutée(s)).",
		time.Now().UTC().Format(time.RFC3339), wf.Name, len(steps),
	))

	return &WorkflowExecutionResult{
		WorkflowName:       wf.Name,
		Success:            true,
		TriggeredAt:        triggeredAt,
		TotalStepsExecuted: len(steps),
		ConditionEvaluated: condEvalInfo,
		Steps:              steps,
		Logs:               logs,
	}, nil
}

// EvaluateCondition évalue une condition de manière déterministe sans eval().
func (e *WorkflowEngineService) EvaluateCondition(
	cond WorkflowCondition,
	context map[string]map[string]any,
	logs *[]string,
) (string, bool, error) {
	resolvedLeft, err := e.interpolator.InterpolateString(cond.LeftOperand, context, true)
	if err != nil {
		return "", false, err
	}

	rightStr := ""
	if cond.RightOperand != nil {
		rightStr = fmt.Sprintf("%v", cond.RightOperand)
	}

	var result bool
	switch cond.Operator {
	case OpEquals:
		result = strings.EqualFold(strings.TrimSpace(resolvedLeft), strings.TrimSpace(rightStr))
	case OpNotEquals:
		result = !strings.EqualFold(strings.TrimSpace(resolvedLeft), strings.TrimSpace(rightStr))
	case OpContains:
		result = strings.Contains(strings.ToLower(resolvedLeft), strings.ToLower(rightStr))
	case OpNotContains:
		result = !strings.Contains(strings.ToLower(resolvedLeft), strings.ToLower(rightStr))
	case OpGreaterThan:
		leftNum, errL := strconv.ParseFloat(strings.TrimSpace(resolvedLeft), 64)
		rightNum, errR := strconv.ParseFloat(strings.TrimSpace(rightStr), 64)
		result = errL == nil && errR == nil && leftNum > rightNum
	case OpLessThan:
		leftNum, errL := strconv.ParseFloat(strings.TrimSpace(resolvedLeft), 64)
		rightNum, errR := strconv.ParseFloat(strings.TrimSpace(rightStr), 64)
		result = errL == nil && errR == nil && leftNum < rightNum
	case OpIsEmpty:
		result = resolvedLeft == ""
	case OpIsNotEmpty:
		result = resolvedLeft != ""
	default:
		return "", false, fmt.Errorf("opérateur inconnu : %s", cond.Operator)
	}

	*logs = append(*logs, fmt.Sprintf(
		`Évaluation condition : '%s' ("%s") %s "%s" => %t`,
		cond.LeftOperand, resolvedLeft, cond.Operator, rightStr, result,
	))

	return resolvedLeft, result, nil
}

func (e *WorkflowEngineService) executeReactionNode(
	node WorkflowReactionNode,
	context map[string]map[string]any,
	logs *[]string,
) (StepExecutionResult, error) {
	resolvedParams, err := e.interpolator.InterpolateMap(node.Parameters, context, true)
	if err != nil {
		return StepExecutionResult{}, err
	}

	paramsJSON, _ := json.Marshal(resolvedParams)
	*logs = append(*logs, fmt.Sprintf(
		"Exécution [%s] -> %s.%s avec params: %s",
		node.ID, node.Service, node.Reaction, string(paramsJSON),
	))

	simulatedOutput := map[string]any{
		"timestamp": time.Now().UTC().Format(time.RFC3339),
		"delivered": true,
	}
	if node.Reaction == "create_calendar_event" {
		simulatedOutput["event_id"] = fmt.Sprintf("evt_%d", time.Now().UnixMilli())
	}

	context[node.ID] = simulatedOutput

	return StepExecutionResult{
		NodeID:           node.ID,
		Service:          node.Service,
		ActionOrReaction: node.Reaction,
		Success:          true,
		InputResolved:    resolvedParams,
		Output:           simulatedOutput,
	}, nil
}
