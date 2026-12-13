package engine

import (
	"testing"

	"area-poc-go/internal/registry"
)

func benchmarkDemoWorkflow() WorkflowDefinition {
	return WorkflowDefinition{
		Name: "Benchmark Workflow 4 REActions",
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
						"message":     "Alerte : {{ trigger.subject }}",
					},
				},
				{
					ID:       "step_3_calendar",
					Service:  "google",
					Reaction: "create_calendar_event",
					Parameters: map[string]any{
						"title":      "Revue : {{ trigger.subject }}",
						"start_time": "2026-11-23T19:00:00Z",
					},
				},
				{
					ID:       "step_4_notion",
					Service:  "notion",
					Reaction: "create_page",
					Parameters: map[string]any{
						"parent_id": "db-12345",
						"title":     "Tâche : {{ trigger.subject }}",
					},
				},
			},
		},
	}
}

func BenchmarkInterpolator_InterpolateMap(b *testing.B) {
	interp := NewInterpolatorService()
	params := map[string]any{
		"channel": "general",
		"content": "Alert from {{ trigger.from }}: {{ trigger.subject }}",
		"tags":    []any{"#urgent", "{{ trigger.priority }}"},
	}
	ctx := map[string]map[string]any{
		"trigger": {
			"from":     "cto@company.com",
			"subject":  "Urgent: Server alert",
			"priority": "P1",
		},
	}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if _, err := interp.InterpolateMap(params, ctx, true); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkValidator_Validate(b *testing.B) {
	reg := registry.NewServiceRegistry()
	interp := NewInterpolatorService()
	val := NewWorkflowValidatorService(reg, interp)
	wf := benchmarkDemoWorkflow()

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if report := val.Validate(wf); !report.Valid {
			b.Fatalf("unexpected validation failure: %v", report.Errors)
		}
	}
}

func BenchmarkEngine_Execute4Reactions(b *testing.B) {
	reg := registry.NewServiceRegistry()
	interp := NewInterpolatorService()
	val := NewWorkflowValidatorService(reg, interp)
	eng := NewWorkflowEngineService(val, interp)
	wf := benchmarkDemoWorkflow()
	payload := map[string]any{
		"from":    "cto@company.com",
		"subject": "Urgent: Serveur en surchauffe",
		"body":    "Intervention requise.",
	}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if _, err := eng.Execute(wf, payload); err != nil {
			b.Fatal(err)
		}
	}
}
