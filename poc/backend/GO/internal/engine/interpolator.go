package engine

import (
	"fmt"
	"regexp"
)

// VariableRef représente une référence extraite au format {{ scope.key }}.
type VariableRef struct {
	Raw   string
	Scope string
	Key   string
}

var (
	// Regex stricte autorisant uniquement la notation {{ scope.key }} sans exécution arbitraire.
	variableRegex     = regexp.MustCompile(`\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*\}\}`)
	genericBraceRegex = regexp.MustCompile(`\{\{.*?\}\}`)
	forbiddenKeys     = map[string]struct{}{
		"__proto__":   {},
		"constructor": {},
		"prototype":   {},
	}
)

// InterpolatorService résout de manière sécurisée les variables {{ scope.key }}.
type InterpolatorService struct{}

// NewInterpolatorService instancie InterpolatorService.
func NewInterpolatorService() *InterpolatorService {
	return &InterpolatorService{}
}

// ExtractVariables extrait toutes les références {{ scope.key }} d'un template.
func (s *InterpolatorService) ExtractVariables(template string) []VariableRef {
	matches := variableRegex.FindAllStringSubmatch(template, -1)
	results := make([]VariableRef, 0, len(matches))
	for _, m := range matches {
		results = append(results, VariableRef{
			Raw:   m[0],
			Scope: m[1],
			Key:   m[2],
		})
	}
	return results
}

// InterpolateString remplace les variables déclarées par leur valeur dans le contexte d'exécution.
func (s *InterpolatorService) InterpolateString(
	template string,
	context map[string]map[string]any,
	strict bool,
) (string, error) {
	var firstErr error

	replaced := variableRegex.ReplaceAllStringFunc(template, func(rawMatch string) string {
		if firstErr != nil {
			return rawMatch
		}

		sub := variableRegex.FindStringSubmatch(rawMatch)
		scope, key := sub[1], sub[2]

		if _, forbidden := forbiddenKeys[key]; forbidden {
			if strict {
				firstErr = fmt.Errorf("erreur de sécurité : accès interdit à la clé '%s' dans '%s'", key, rawMatch)
			}
			return ""
		}

		scopeData, hasScope := context[scope]
		if !hasScope || scopeData == nil {
			if strict {
				firstErr = fmt.Errorf("erreur d'interpolation : la variable '%s' est introuvable. Portée '%s' non déclarée", rawMatch, scope)
			}
			return ""
		}

		val, hasKey := scopeData[key]
		if !hasKey {
			if strict {
				firstErr = fmt.Errorf("erreur d'interpolation : la variable '%s' est introuvable. Clé '%s' non déclarée dans '%s'", rawMatch, key, scope)
			}
			return ""
		}

		if val == nil {
			return ""
		}
		return fmt.Sprintf("%v", val)
	})

	if firstErr != nil {
		return "", firstErr
	}

	if strict {
		if invalid := genericBraceRegex.FindString(replaced); invalid != "" {
			return "", fmt.Errorf("erreur de sécurité / syntaxe : expression de variable invalide ou non autorisée : '%s'. Seul le format '{{ scope.key }}' est permis", invalid)
		}
	}

	return replaced, nil
}

// InterpolateMap résout récursivement toutes les valeurs d'une map de paramètres.
func (s *InterpolatorService) InterpolateMap(
	params map[string]any,
	context map[string]map[string]any,
	strict bool,
) (map[string]any, error) {
	if params == nil {
		return map[string]any{}, nil
	}
	resolved, err := s.interpolateAny(params, context, strict)
	if err != nil {
		return nil, err
	}
	resMap, _ := resolved.(map[string]any)
	return resMap, nil
}

func (s *InterpolatorService) interpolateAny(
	val any,
	context map[string]map[string]any,
	strict bool,
) (any, error) {
	switch v := val.(type) {
	case string:
		return s.InterpolateString(v, context, strict)
	case []any:
		out := make([]any, len(v))
		for i, item := range v {
			res, err := s.interpolateAny(item, context, strict)
			if err != nil {
				return nil, err
			}
			out[i] = res
		}
		return out, nil
	case []string:
		out := make([]string, len(v))
		for i, item := range v {
			res, err := s.InterpolateString(item, context, strict)
			if err != nil {
				return nil, err
			}
			out[i] = res
		}
		return out, nil
	case map[string]any:
		out := make(map[string]any, len(v))
		for k, item := range v {
			res, err := s.interpolateAny(item, context, strict)
			if err != nil {
				return nil, err
			}
			out[k] = res
		}
		return out, nil
	default:
		return val, nil
	}
}
