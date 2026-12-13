package workflows

import "area-poc-go/internal/engine"

// TriggerExecutionDto représente le payload d'événement initial pour exécuter un workflow.
type TriggerExecutionDto struct {
	Payload map[string]any `json:"payload" binding:"required"`
}

// SaveWorkflowResponse est la réponse retournée lors de la création/validation d'un workflow.
type SaveWorkflowResponse struct {
	ID       string                    `json:"id" example:"demo-workflow-4-reactions"`
	Message  string                    `json:"message" example:"Workflow validé et enregistré avec succès."`
	Workflow engine.WorkflowDefinition `json:"workflow"`
}

// ErrorResponse représente une erreur HTTP standard de l'API.
type ErrorResponse struct {
	Message string   `json:"message"`
	Errors  []string `json:"errors,omitempty"`
}
