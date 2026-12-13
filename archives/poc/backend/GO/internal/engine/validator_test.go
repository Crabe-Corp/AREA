package engine

import (
	"strings"
	"testing"

	"area-poc-go/internal/registry"
)

func newTestValidator() *WorkflowValidatorService {
	return NewWorkflowValidatorService(registry.NewServiceRegistry(), NewInterpolatorService())
}

func TestValidator_RejectsMissingTrigger(t *testing.T) {
	v := newTestValidator()
	report := v.Validate(WorkflowDefinition{Name: "No Trigger Workflow"})
	if report.Valid {
		t.Fatal("le workflow sans trigger devrait être invalide")
	}
	if len(report.Errors) == 0 || !strings.Contains(report.Errors[0], "trigger initial") {
		t.Errorf("message d'erreur inattendu : %v", report.Errors)
	}
}

func TestValidator_RejectsUnknownServiceOrAction(t *testing.T) {
	v := newTestValidator()
	report := v.Validate(WorkflowDefinition{
		Name: "Unknown Service Workflow",
		Trigger: &WorkflowTrigger{
			ID:      "trigger",
			Service: "fake_service",
			Action:  "fake_action",
		},
	})
	if report.Valid {
		t.Fatal("le workflow avec service inconnu devrait être invalide")
	}
	if len(report.Errors) == 0 || !strings.Contains(report.Errors[0], "introuvable pour le service 'fake_service'") {
		t.Errorf("message d'erreur inattendu : %v", report.Errors)
	}
}

func TestValidator_RejectsUndeclaredVariable(t *testing.T) {
	v := newTestValidator()
	report := v.Validate(WorkflowDefinition{
		Name: "Invalid Variable Ref",
		Trigger: &WorkflowTrigger{
			ID:      "trigger",
			Service: "google",
			Action:  "new_email_received",
		},
		LinearReactions: []WorkflowReactionNode{
			{
				ID:       "node_1",
				Service:  "discord",
				Reaction: "send_channel_message",
				Parameters: map[string]any{
					"channel_id": "123",
					"content":    "Message: {{ trigger.undeclared_key }}",
				},
			},
		},
	})
	if report.Valid {
		t.Fatal("le workflow référençant une clé non déclarée devrait être invalide")
	}
	found := false
	for _, e := range report.Errors {
		if strings.Contains(e, "La clé 'undeclared_key' n'est pas déclarée") {
			found = true
			break
		}
	}
	if !found {
		t.Errorf("erreur attendue non trouvée : %v", report.Errors)
	}
}

func TestValidator_AcceptsValidWorkflowWithCondition(t *testing.T) {
	v := newTestValidator()
	report := v.Validate(WorkflowDefinition{
		Name: "Valid Workflow",
		Trigger: &WorkflowTrigger{
			ID:      "trigger",
			Service: "google",
			Action:  "new_email_received",
		},
		LinearReactions: []WorkflowReactionNode{
			{
				ID:       "node_1",
				Service:  "discord",
				Reaction: "send_channel_message",
				Parameters: map[string]any{
					"channel_id": "general",
					"content":    "Email reçu de {{ trigger.from }} avec objet {{ trigger.subject }}",
				},
			},
		},
		ConditionNode: &WorkflowConditionNode{
			ID: "cond_1",
			Condition: WorkflowCondition{
				LeftOperand:  "{{ trigger.subject }}",
				Operator:     OpContains,
				RightOperand: "Urgent",
			},
			ThenReactions: []WorkflowReactionNode{
				{
					ID:       "node_then_teams",
					Service:  "microsoft",
					Reaction: "send_teams_message",
					Parameters: map[string]any{
						"webhook_url": "https://webhook.teams",
						"message":     "Alerte: {{ trigger.subject }}",
					},
				},
			},
			ElseReactions: []WorkflowReactionNode{
				{
					ID:       "node_else_discord",
					Service:  "discord",
					Reaction: "send_channel_message",
					Parameters: map[string]any{
						"channel_id": "archive",
						"content":    "Archive: {{ trigger.subject }}",
					},
				},
			},
		},
	})

	if !report.Valid || len(report.Errors) != 0 {
		t.Fatalf("le workflow valide a été rejeté : %v", report.Errors)
	}
}
