package engine

import (
	"testing"
)

func TestInterpolator_ExtractVariables(t *testing.T) {
	interp := NewInterpolatorService()
	template := "Bonjour {{ trigger.name }}, alerte {{ trigger.level }} sur {{ node_1.host }} !"
	vars := interp.ExtractVariables(template)

	if len(vars) != 3 {
		t.Fatalf("3 variables attendues, reçu %d", len(vars))
	}
	if vars[0].Scope != "trigger" || vars[0].Key != "name" {
		t.Errorf("var[0] inattendue : %+v", vars[0])
	}
	if vars[2].Scope != "node_1" || vars[2].Key != "host" {
		t.Errorf("var[2] inattendue : %+v", vars[2])
	}
}

func TestInterpolator_InterpolateString(t *testing.T) {
	interp := NewInterpolatorService()
	ctx := map[string]map[string]any{
		"trigger": {
			"from":    "alice@epitech.eu",
			"subject": "Demande urgente de support",
		},
	}

	res, err := interp.InterpolateString("Ticket reçu de {{ trigger.from }} : {{ trigger.subject }}", ctx, true)
	if err != nil {
		t.Fatalf("erreur inattendue : %v", err)
	}
	expected := "Ticket reçu de alice@epitech.eu : Demande urgente de support"
	if res != expected {
		t.Errorf("attendu '%s', reçu '%s'", expected, res)
	}
}

func TestInterpolator_StrictRejectsUnknownAndInjections(t *testing.T) {
	interp := NewInterpolatorService()
	ctx := map[string]map[string]any{
		"trigger": {
			"safe_key": "hello",
		},
	}

	cases := []string{
		"Valeur : {{ trigger.unknown_key }}",
		"Résultat : {{ trigger.process.exit(1) }}",
		"Résultat : {{ trigger.__proto__ }}",
		"Résultat : {{ trigger.constructor }}",
	}

	for _, tpl := range cases {
		if _, err := interp.InterpolateString(tpl, ctx, true); err == nil {
			t.Errorf("une erreur était attendue pour le template '%s'", tpl)
		}
	}
}

func TestInterpolator_InterpolateMapRecursive(t *testing.T) {
	interp := NewInterpolatorService()
	params := map[string]any{
		"channel": "general",
		"tags":    []any{"#urgent", "{{ trigger.priority }}"},
		"metadata": map[string]any{
			"sender": "{{ trigger.from }}",
			"count":  42,
		},
	}
	ctx := map[string]map[string]any{
		"trigger": {
			"priority": "P1",
			"from":     "ops@company.com",
		},
	}

	resolved, err := interp.InterpolateMap(params, ctx, true)
	if err != nil {
		t.Fatalf("erreur inattendue : %v", err)
	}

	if resolved["channel"] != "general" {
		t.Errorf("channel inattendu : %v", resolved["channel"])
	}
	tags := resolved["tags"].([]any)
	if tags[1] != "P1" {
		t.Errorf("tags[1] attendu 'P1', reçu %v", tags[1])
	}
	meta := resolved["metadata"].(map[string]any)
	if meta["sender"] != "ops@company.com" || meta["count"] != 42 {
		t.Errorf("metadata inattendue : %+v", meta)
	}
}
