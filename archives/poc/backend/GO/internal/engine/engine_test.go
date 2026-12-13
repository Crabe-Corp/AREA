package engine

import (
	"testing"

	"area-poc-go/internal/registry"
)

func newTestEngine() *WorkflowEngineService {
	reg := registry.NewServiceRegistry()
	interp := NewInterpolatorService()
	val := NewWorkflowValidatorService(reg, interp)
	return NewWorkflowEngineService(val, interp)
}

func TestEngine_Executes4ReactionsWhenConditionTrue(t *testing.T) {
	eng := newTestEngine()

	wf := WorkflowDefinition{
		Name: "Workflow Démo ≥ 4 REActions",
		Trigger: &WorkflowTrigger{
			ID:      "trigger",
			Service: "google",
			Action:  "new_email_received",
		},
		LinearReactions: []WorkflowReactionNode{
			{
				ID:       "step_1_discord",
				Service:  "discord",
				Reaction: "send_channel_message",
				Parameters: map[string]any{
					"channel_id": "ops-feed",
					"content":    "Nouveau message de {{ trigger.from }}",
				},
			},
		},
		ConditionNode: &WorkflowConditionNode{
			ID: "cond_urgent",
			Condition: WorkflowCondition{
				LeftOperand:  "{{ trigger.subject }}",
				Operator:     OpContains,
				RightOperand: "Urgent",
			},
			ThenReactions: []WorkflowReactionNode{
				{
					ID:       "step_2_teams",
					Service:  "microsoft",
					Reaction: "send_teams_message",
					Parameters: map[string]any{
						"webhook_url": "https://msteams.webhook",
						"message":     "Alerte immédiate pour : {{ trigger.subject }}",
					},
				},
				{
					ID:       "step_3_calendar",
					Service:  "google",
					Reaction: "create_calendar_event",
					Parameters: map[string]any{
						"title":      "Revue de crise : {{ trigger.subject }}",
						"start_time": "2026-11-23T19:00:00Z",
					},
				},
				{
					ID:       "step_4_notion",
					Service:  "notion",
					Reaction: "create_page",
					Parameters: map[string]any{
						"parent_id": "db-12345",
						"title":     "Tâche prioritaire : {{ trigger.subject }}",
					},
				},
			},
			ElseReactions: []WorkflowReactionNode{
				{
					ID:       "step_fallback_discord",
					Service:  "discord",
					Reaction: "send_channel_message",
					Parameters: map[string]any{
						"channel_id": "daily-logs",
						"content":    "E-mail standard archivé.",
					},
				},
			},
		},
	}

	res, err := eng.Execute(wf, map[string]any{
		"from":    "cto@company.com",
		"subject": "Urgent: Serveur en surchauffe",
		"body":    "Intervention requise immédiatement.",
	})
	if err != nil {
		t.Fatalf("exécution échouée : %v", err)
	}

	if !res.Success || res.TotalStepsExecuted != 4 {
		t.Fatalf("attendu success=true et 4 steps, reçu success=%v, steps=%d", res.Success, res.TotalStepsExecuted)
	}
	if res.ConditionEvaluated == nil || !res.ConditionEvaluated.Result {
		t.Fatalf("condition THEN attendue true")
	}
	if res.Steps[0].InputResolved["content"] != "Nouveau message de cto@company.com" {
		t.Errorf("step 1 content inattendu : %v", res.Steps[0].InputResolved["content"])
	}
	if res.Steps[3].InputResolved["title"] != "Tâche prioritaire : Urgent: Serveur en surchauffe" {
		t.Errorf("step 4 title inattendu : %v", res.Steps[3].InputResolved["title"])
	}
}

func TestEngine_ExecutesElseBranchWhenConditionFalse(t *testing.T) {
	eng := newTestEngine()

	wf := WorkflowDefinition{
		Name: "Workflow Branching Test",
		Trigger: &WorkflowTrigger{
			ID:      "trigger",
			Service: "google",
			Action:  "new_email_received",
		},
		ConditionNode: &WorkflowConditionNode{
			ID: "cond_urgent",
			Condition: WorkflowCondition{
				LeftOperand:  "{{ trigger.subject }}",
				Operator:     OpContains,
				RightOperand: "Urgent",
			},
			ThenReactions: []WorkflowReactionNode{
				{
					ID:       "node_then",
					Service:  "discord",
					Reaction: "send_channel_message",
					Parameters: map[string]any{
						"channel_id": "urgent",
						"content":    "Urgent",
					},
				},
			},
			ElseReactions: []WorkflowReactionNode{
				{
					ID:       "node_else",
					Service:  "discord",
					Reaction: "send_channel_message",
					Parameters: map[string]any{
						"channel_id": "standard",
						"content":    "Standard: {{ trigger.subject }}",
					},
				},
			},
		},
	}

	res, err := eng.Execute(wf, map[string]any{
		"from":    "newsletter@news.com",
		"subject": "Newsletter mensuelle Novembre",
		"body":    "Voici le résumé...",
	})
	if err != nil {
		t.Fatalf("exécution échouée : %v", err)
	}

	if res.ConditionEvaluated == nil || res.ConditionEvaluated.Result {
		t.Fatal("condition ELSE attendue false")
	}
	if res.TotalStepsExecuted != 1 || res.Steps[0].NodeID != "node_else" {
		t.Fatalf("attendu 1 step node_else, reçu %+v", res.Steps)
	}
	if res.Steps[0].InputResolved["content"] != "Standard: Newsletter mensuelle Novembre" {
		t.Errorf("contenu ELSE inattendu : %v", res.Steps[0].InputResolved["content"])
	}
}
