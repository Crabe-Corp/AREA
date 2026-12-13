package workflows

import (
	"errors"
	"fmt"
	"sync"
	"time"

	"area-poc-go/internal/engine"
)

// ErrWorkflowNotFound est retournée lorsqu'un workflow demandé n'existe pas.
var ErrWorkflowNotFound = errors.New("workflow introuvable")

// WorkflowsService gère le stockage en mémoire et l'exécution des workflows.
type WorkflowsService struct {
	mu        sync.RWMutex
	order     []string
	workflows map[string]engine.WorkflowDefinition
	validator *engine.WorkflowValidatorService
	engine    *engine.WorkflowEngineService
}

// NewWorkflowsService instancie WorkflowsService et précharge le workflow de démo.
func NewWorkflowsService(
	validator *engine.WorkflowValidatorService,
	eng *engine.WorkflowEngineService,
) *WorkflowsService {
	s := &WorkflowsService{
		workflows: make(map[string]engine.WorkflowDefinition),
		validator: validator,
		engine:    eng,
	}
	s.createPreloadedDemoWorkflow()
	return s
}

// SaveWorkflow valide structurellement puis enregistre un workflow en mémoire.
func (s *WorkflowsService) SaveWorkflow(wf engine.WorkflowDefinition) (SaveWorkflowResponse, error) {
	if err := s.validator.AssertValid(wf); err != nil {
		return SaveWorkflowResponse{}, err
	}

	id := wf.ID
	if id == "" {
		id = fmt.Sprintf("wf_%d", time.Now().UnixMilli())
	}
	wf.ID = id

	s.mu.Lock()
	if _, exists := s.workflows[id]; !exists {
		s.order = append(s.order, id)
	}
	s.workflows[id] = wf
	s.mu.Unlock()

	return SaveWorkflowResponse{
		ID:       id,
		Message:  "Workflow validé et enregistré avec succès.",
		Workflow: wf,
	}, nil
}

// GetWorkflow récupère un workflow par son identifiant.
func (s *WorkflowsService) GetWorkflow(id string) (engine.WorkflowDefinition, error) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	wf, ok := s.workflows[id]
	if !ok {
		return engine.WorkflowDefinition{}, fmt.Errorf("%w: '%s'", ErrWorkflowNotFound, id)
	}
	return wf, nil
}

// GetAllWorkflows retourne tous les workflows enregistrés.
func (s *WorkflowsService) GetAllWorkflows() []engine.WorkflowDefinition {
	s.mu.RLock()
	defer s.mu.RUnlock()
	res := make([]engine.WorkflowDefinition, 0, len(s.order))
	for _, id := range s.order {
		res = append(res, s.workflows[id])
	}
	return res
}

// RunWorkflow déclenche l'exécution d'un workflow existant avec le payload fourni.
func (s *WorkflowsService) RunWorkflow(id string, payload map[string]any) (*engine.WorkflowExecutionResult, error) {
	wf, err := s.GetWorkflow(id)
	if err != nil {
		return nil, err
	}
	return s.engine.Execute(wf, payload)
}

func (s *WorkflowsService) createPreloadedDemoWorkflow() {
	demo := engine.WorkflowDefinition{
		ID:          "demo-workflow-4-reactions",
		Name:        "Alerte E-mail & Dispatch Multi-Services (≥ 4 REActions)",
		Description: `Déclencheur Gmail -> Si contient "Urgent" -> Discord + Teams + Calendar + Notion`,
		Trigger: &engine.WorkflowTrigger{
			ID:      "trigger",
			Service: "google",
			Action:  "new_email_received",
		},
		LinearReactions: []engine.WorkflowReactionNode{
			{
				ID:       "node_1",
				Service:  "discord",
				Reaction: "send_channel_message",
				Parameters: map[string]any{
					"channel_id": "general-alerts",
					"content":    `Nouveau message reçu de {{ trigger.from }} : "{{ trigger.subject }}"`,
				},
			},
		},
		ConditionNode: &engine.WorkflowConditionNode{
			ID: "cond_1",
			Condition: engine.WorkflowCondition{
				LeftOperand:  "{{ trigger.subject }}",
				Operator:     engine.OpContains,
				RightOperand: "Urgent",
			},
			ThenReactions: []engine.WorkflowReactionNode{
				{
					ID:       "node_2_teams",
					Service:  "microsoft",
					Reaction: "send_teams_message",
					Parameters: map[string]any{
						"webhook_url": "https://outlook.office.com/webhook/urgent",
						"message":     "ALERTE URGENTE : {{ trigger.subject }} par {{ trigger.from }}",
					},
				},
				{
					ID:       "node_3_calendar",
					Service:  "google",
					Reaction: "create_calendar_event",
					Parameters: map[string]any{
						"title":      "Revue urgente : {{ trigger.subject }}",
						"start_time": "2026-11-23T18:00:00Z",
					},
				},
				{
					ID:       "node_4_notion",
					Service:  "notion",
					Reaction: "create_page",
					Parameters: map[string]any{
						"parent_id": "421e0947-4cd7-8107-9894-c71fd85d697f",
						"title":     "Action Requise : {{ trigger.subject }}",
					},
				},
			},
			ElseReactions: []engine.WorkflowReactionNode{
				{
					ID:       "node_else_discord",
					Service:  "discord",
					Reaction: "send_channel_message",
					Parameters: map[string]any{
						"channel_id": "daily-digest",
						"content":    "Message standard archivé : {{ trigger.subject }}",
					},
				},
			},
		},
	}

	s.order = append(s.order, demo.ID)
	s.workflows[demo.ID] = demo
}
