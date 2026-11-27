package engine

import (
	"encoding/json"
	"fmt"
	"strings"

	"area-poc-go/internal/registry"
)

// ValidationReport représente le résultat d'une validation structurelle de workflow.
type ValidationReport struct {
	Valid  bool     `json:"valid"`
	Errors []string `json:"errors"`
}

// ValidationError est retournée lorsqu'un workflow échoue à la validation structurelle.
type ValidationError struct {
	Errors []string
}

func (e *ValidationError) Error() string {
	return fmt.Sprintf("Validation structurelle du workflow échouée : %s", strings.Join(e.Errors, "; "))
}

// WorkflowValidatorService vérifie la validité structurelle d'un workflow avant sauvegarde/exécution.
type WorkflowValidatorService struct {
	registry     *registry.ServiceRegistry
	interpolator *InterpolatorService
}

// NewWorkflowValidatorService instancie WorkflowValidatorService.
func NewWorkflowValidatorService(reg *registry.ServiceRegistry, interp *InterpolatorService) *WorkflowValidatorService {
	return &WorkflowValidatorService{
		registry:     reg,
		interpolator: interp,
	}
}

// Validate vérifie :
// 1. Trigger défini et action existante dans le registre
// 2. Unicité des identifiants de nœuds
// 3. Max 1 condition non-imbriquée avec branches terminales sans fusion
// 4. Validité statique des clés d'interpolation {{ scope.key }}
func (v *WorkflowValidatorService) Validate(wf WorkflowDefinition) ValidationReport {
	var errors []string
	availableScopes := make(map[string]map[string]struct{})
	seenNodeIDs := make(map[string]struct{})

	// 1. Validation du Trigger
	if wf.Trigger == nil {
		errors = append(errors, "Le workflow doit obligatoirement comporter un trigger initial.")
	} else {
		action, ok := v.registry.FindAction(wf.Trigger.Service, wf.Trigger.Action)
		if !ok {
			errors = append(errors, fmt.Sprintf(
				"Trigger invalide : Action '%s' introuvable pour le service '%s'.",
				wf.Trigger.Action, wf.Trigger.Service,
			))
		} else {
			triggerOutputs := make(map[string]struct{}, len(action.Outputs))
			for _, o := range action.Outputs {
				triggerOutputs[o.Key] = struct{}{}
			}
			availableScopes["trigger"] = triggerOutputs
		}
	}

	validateReaction := func(node WorkflowReactionNode, branchName string) {
		if node.ID == "" {
			errors = append(errors, fmt.Sprintf("Un nœud dans %s n'a pas d'identifiant 'id'.", branchName))
			return
		}

		if _, exists := seenNodeIDs[node.ID]; exists || node.ID == "trigger" {
			errors = append(errors, fmt.Sprintf(
				"Identifiant de nœud en double : '%s'. Chaque nœud doit avoir un id unique.",
				node.ID,
			))
		}
		seenNodeIDs[node.ID] = struct{}{}

		reaction, ok := v.registry.FindReaction(node.Service, node.Reaction)
		if !ok {
			errors = append(errors, fmt.Sprintf(
				"Nœud '%s' : Réaction '%s' introuvable dans le service '%s'.",
				node.ID, node.Reaction, node.Service,
			))
		} else {
			outputs := make(map[string]struct{}, len(reaction.Outputs))
			for _, o := range reaction.Outputs {
				outputs[o.Key] = struct{}{}
			}
			availableScopes[node.ID] = outputs
		}

		rawParams, _ := json.Marshal(node.Parameters)
		vars := v.interpolator.ExtractVariables(string(rawParams))
		for _, vr := range vars {
			scopeKeys, hasScope := availableScopes[vr.Scope]
			if !hasScope {
				errors = append(errors, fmt.Sprintf(
					"Nœud '%s' : Référence à une portée inconnue '%s' dans '%s'. Seules les sorties des étapes antérieures sont autorisées.",
					node.ID, vr.Scope, vr.Raw,
				))
			} else if _, hasKey := scopeKeys[vr.Key]; !hasKey {
				errors = append(errors, fmt.Sprintf(
					"Nœud '%s' : La clé '%s' n'est pas déclarée par la source '%s'. Clés disponibles : [%s].",
					node.ID, vr.Key, vr.Scope, joinKeys(scopeKeys),
				))
			}
		}
	}

	// 2. Validation des réactions linéaires
	for _, node := range wf.LinearReactions {
		validateReaction(node, "la chaîne linéaire")
	}

	// 3. Validation de la condition et des branches terminales
	if wf.ConditionNode != nil {
		cond := wf.ConditionNode
		if _, exists := seenNodeIDs[cond.ID]; exists {
			errors = append(errors, fmt.Sprintf("Identifiant de condition en double : '%s'.", cond.ID))
		}
		seenNodeIDs[cond.ID] = struct{}{}

		if cond.Condition.Operator == "" || cond.Condition.LeftOperand == "" {
			errors = append(errors, fmt.Sprintf(
				"La condition '%s' est incomplète (opérateur ou opérande manquant).",
				cond.ID,
			))
		} else {
			condVars := v.interpolator.ExtractVariables(cond.Condition.LeftOperand)
			for _, vr := range condVars {
				scopeKeys, hasScope := availableScopes[vr.Scope]
				if !hasScope {
					errors = append(errors, fmt.Sprintf(
						"Condition '%s' : Référence à une variable non déclarée '%s'.",
						cond.ID, vr.Raw,
					))
				} else if _, hasKey := scopeKeys[vr.Key]; !hasKey {
					errors = append(errors, fmt.Sprintf(
						"Condition '%s' : Référence à une variable non déclarée '%s'.",
						cond.ID, vr.Raw,
					))
				}
			}
		}

		if len(cond.ThenReactions) == 0 {
			errors = append(errors, fmt.Sprintf(
				"La condition '%s' doit comporter au moins une réaction dans la branche 'then_reactions'.",
				cond.ID,
			))
		} else {
			for _, node := range cond.ThenReactions {
				validateReaction(node, "la branche 'then_reactions'")
			}
		}

		for _, node := range cond.ElseReactions {
			validateReaction(node, "la branche 'else_reactions'")
		}
	}

	return ValidationReport{
		Valid:  len(errors) == 0,
		Errors: errors,
	}
}

// AssertValid lève une *ValidationError si le workflow est invalide.
func (v *WorkflowValidatorService) AssertValid(wf WorkflowDefinition) error {
	report := v.Validate(wf)
	if !report.Valid {
		return &ValidationError{Errors: report.Errors}
	}
	return nil
}

func joinKeys(m map[string]struct{}) string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	return strings.Join(keys, ", ")
}
