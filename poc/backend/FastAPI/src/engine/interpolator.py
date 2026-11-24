# src/engine/interpolator.py
"""Moteur d'interpolation (Templating) strict et sécurisé pour AREA.

Garanties de sécurité :
- Aucune exécution de code (zéro eval(), zéro exec(), zéro Jinja2 non contrôlé).
- Seul le format exact `{{ scope.key }}` est accepté (caractères alphanumériques et _).
- Blocage explicite des attributs dunder Python (`__class__`, `__proto__`, etc.).
- Comportement déterministe : lève une `InterpolationError` si une variable est
  introuvable ou si une expression invalide subsiste en mode strict.
"""

import re
from typing import Any


class InterpolationError(ValueError):
    """Erreur déterministe levée lorsqu'une variable ne peut pas être résolue."""


class Interpolator:
    # Autorise uniquement {{ scope.key }} avec lettres/chiffres/underscores
    VARIABLE_REGEX = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)\s*\}\}")
    # Détecte tout bloc {{ ... }} résiduel (ex: injection ou syntaxe invalide)
    GENERIC_BRACE_REGEX = re.compile(r"\{\{.*?\}\}")

    def extract_variables(self, template: str) -> list[dict[str, str]]:
        """Extrait toutes les références de variables valides d'une chaîne."""
        variables = []
        for match in self.VARIABLE_REGEX.finditer(template):
            variables.append(
                {
                    "raw": match.group(0),
                    "scope": match.group(1),
                    "key": match.group(2),
                }
            )
        return variables

    def interpolate_string(
        self,
        template: str,
        context: dict[str, dict[str, Any]],
        strict: bool = True,
    ) -> str:
        """Remplace les balises {{ scope.key }} par leur valeur dans le contexte."""

        def replace_match(match: re.Match) -> str:
            raw = match.group(0)
            scope = match.group(1)
            key = match.group(2)

            # Sécurité : bloquer tout accès aux attributs spéciaux / dunder
            if key.startswith("__") or scope.startswith("__"):
                raise InterpolationError(
                    f"Accès interdit à l'attribut spécial dans '{raw}'."
                )

            scope_data = context.get(scope)
            if not isinstance(scope_data, dict) or key not in scope_data:
                if strict:
                    raise InterpolationError(
                        f"Variable non résolue : '{raw}' est introuvable "
                        f"(portée '{scope}' ou clé '{key}' non déclarée)."
                    )
                return ""

            val = scope_data[key]
            return "" if val is None else str(val)

        replaced = self.VARIABLE_REGEX.sub(replace_match, template)

        # En mode strict, vérifier qu'aucune expression {{ ... }} malformée/malveillante ne subsiste
        if strict:
            leftover = self.GENERIC_BRACE_REGEX.findall(replaced)
            if leftover:
                raise InterpolationError(
                    f"Expression de variable invalide ou non autorisée : '{leftover[0]}'. "
                    "Seul le format '{{ scope.key }}' est permis."
                )

        return replaced

    def interpolate_object(
        self,
        obj: Any,
        context: dict[str, dict[str, Any]],
        strict: bool = True,
    ) -> Any:
        """Résout récursivement toutes les variables dans une structure (str, list, dict)."""
        if isinstance(obj, str):
            return self.interpolate_string(obj, context, strict=strict)
        if isinstance(obj, list):
            return [
                self.interpolate_object(item, context, strict=strict)
                for item in obj
            ]
        if isinstance(obj, dict):
            return {
                k: self.interpolate_object(v, context, strict=strict)
                for k, v in obj.items()
            }
        return obj
