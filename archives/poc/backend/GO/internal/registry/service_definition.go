package registry

// ParameterDefinition décrit un paramètre d'entrée d'une action ou réaction.
type ParameterDefinition struct {
	Name        string `json:"name"`
	Description string `json:"description"`
	Type        string `json:"type"` // string | number | boolean | json
	Required    bool   `json:"required"`
	Example     any    `json:"example,omitempty"`
}

// OutputKeyDefinition décrit une clé de sortie produite par une action ou réaction.
type OutputKeyDefinition struct {
	Key         string `json:"key"`
	Description string `json:"description"`
	Type        string `json:"type"` // string | number | boolean | json
	Example     any    `json:"example,omitempty"`
}

// ActionDefinition décrit un déclencheur (Action) supporté par un service.
type ActionDefinition struct {
	Name        string                `json:"name"`
	Description string                `json:"description"`
	Parameters  []ParameterDefinition `json:"parameters,omitempty"`
	Outputs     []OutputKeyDefinition `json:"outputs"`
}

// ReactionDefinition décrit une réaction (REAction) supportée par un service.
type ReactionDefinition struct {
	Name        string                `json:"name"`
	Description string                `json:"description"`
	Parameters  []ParameterDefinition `json:"parameters"`
	Outputs     []OutputKeyDefinition `json:"outputs,omitempty"`
}

// ServiceDefinition regroupe les actions et réactions d'un service tiers.
type ServiceDefinition struct {
	Name        string               `json:"name"`
	Description string               `json:"description,omitempty"`
	Actions     []ActionDefinition   `json:"actions"`
	Reactions   []ReactionDefinition `json:"reactions"`
}
