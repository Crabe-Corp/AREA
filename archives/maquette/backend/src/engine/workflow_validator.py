# src/engine/workflow_validator.py
"""Validateur structurel de workflows à la sauvegarde.

Vérifie avant tout enregistrement :
1. Présence d'un trigger valide existant dans le ServiceRegistry.
2. Unicité des identifiants de nœuds (aucun doublon, aucun conflit avec 'trigger').
3. Existence de chaque service/réaction utilisée.
4. Respect des contraintes sujet : max 1 condition non imbriquée, 2 branches terminales sans fusion.
5. Validation statique des clés d'interpolation : toute variable `{{ scope.key }}`
   doit référencer une clé déclarée dans les sorties d'une étape antérieure.
"""

import json
from src.engine.interpolator import Interpolator
from src.services.services_functions import ServiceRegistry, service_registry

VALID_OPERATORS = {
    "equals",
    "not_equals",
    "contains",
    "not_contains",
    "greater_than",
    "less_than",
    "is_empty",
    "is_not_empty",
}


class WorkflowValidationError(ValueError):
    """Erreur levée lors de l'échec de la validation structurelle d'un workflow."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("Validation structurelle du workflow échouée : " + "; ".join(errors))


class WorkflowValidator:
    def __init__(
        self,
        registry: ServiceRegistry | None = None,
        interpolator: Interpolator | None = None,
    ):
        self.registry = registry or service_registry
        self.interpolator = interpolator or Interpolator()

    def validate(self, workflow: dict) -> dict:
        """Retourne {'valid': bool, 'errors': list[str]}."""
        errors: list[str] = []
        available_scopes: dict[str, set[str]] = {}
        seen_node_ids: set[str] = set()

        # 1. Validation du Trigger
        trigger = workflow.get("trigger")
        if not trigger or not isinstance(trigger, dict):
            errors.append("Le workflow doit obligatoirement comporter un trigger initial.")
        else:
            svc = trigger.get("service", "")
            act = trigger.get("action", "")
            action_def = self.registry.find_action(svc, act)
            if not action_def:
                errors.append(
                    f"Trigger invalide : Action '{act}' introuvable pour le service '{svc}'."
                )
            else:
                available_scopes["trigger"] = {
                    o["key"] for o in action_def.get("outputs", [])
                }

        def validate_reaction(node: dict, branch_name: str) -> None:
            node_id = node.get("id")
            if not node_id:
                errors.append(f"Un nœud dans {branch_name} n'a pas d'identifiant 'id'.")
                return

            if node_id in seen_node_ids or node_id == "trigger":
                errors.append(
                    f"Identifiant de nœud en double : '{node_id}'. Chaque nœud doit avoir un id unique."
                )
            seen_node_ids.add(node_id)

            # Interdire l'imbrication de conditions dans une branche
            if "condition_node" in node or "condition" in node:
                errors.append(
                    f"Nœud '{node_id}' : Condition imbriquée interdite (max 1 condition non imbriquée)."
                )

            svc = node.get("service", "")
            react = node.get("reaction", "")
            reaction_def = self.registry.find_reaction(svc, react)
            if not reaction_def:
                errors.append(
                    f"Nœud '{node_id}' : Réaction '{react}' introuvable dans le service '{svc}'."
                )
            else:
                available_scopes[node_id] = {
                    o["key"] for o in reaction_def.get("outputs", [])
                }

            # Validation statique des variables utilisées dans les paramètres
            params_str = json.dumps(node.get("parameters", {}))
            for var in self.interpolator.extract_variables(params_str):
                scope = var["scope"]
                key = var["key"]
                if scope not in available_scopes:
                    errors.append(
                        f"Nœud '{node_id}' : Référence à une portée inconnue '{scope}' "
                        f"dans '{var['raw']}'. Seules les sorties des étapes antérieures sont autorisées."
                    )
                elif key not in available_scopes[scope]:
                    declared = ", ".join(sorted(available_scopes[scope]))
                    errors.append(
                        f"Nœud '{node_id}' : La clé '{key}' n'est pas déclarée par la source '{scope}'. "
                        f"Clés disponibles : [{declared}]."
                    )

        # 2. Validation des réactions linéaires
        for node in workflow.get("linear_reactions") or []:
            validate_reaction(node, "la chaîne linéaire")

        # 3. Validation de la condition (max 1 non imbriquée, 2 branches terminales sans fusion)
        cond_node = workflow.get("condition_node")
        if cond_node:
            cond_id = cond_node.get("id", "cond_1")
            if cond_id in seen_node_ids:
                errors.append(f"Identifiant de condition en double : '{cond_id}'.")
            seen_node_ids.add(cond_id)

            cond = cond_node.get("condition") or {}
            operator = cond.get("operator")
            left_operand = cond.get("left_operand")

            if not operator or not left_operand:
                errors.append(
                    f"La condition '{cond_id}' est incomplète (opérateur ou opérande manquant)."
                )
            elif operator not in VALID_OPERATORS:
                errors.append(
                    f"Condition '{cond_id}' : Opérateur '{operator}' non supporté."
                )
            else:
                for var in self.interpolator.extract_variables(str(left_operand)):
                    scope = var["scope"]
                    key = var["key"]
                    if scope not in available_scopes or key not in available_scopes[scope]:
                        errors.append(
                            f"Condition '{cond_id}' : Référence à une variable non déclarée '{var['raw']}'."
                        )

            then_reactions = cond_node.get("then_reactions") or []
            if not then_reactions:
                errors.append(
                    f"La condition '{cond_id}' doit comporter au moins une réaction dans 'then_reactions'."
                )
            else:
                for node in then_reactions:
                    validate_reaction(node, "la branche 'then_reactions'")

            for node in cond_node.get("else_reactions") or []:
                validate_reaction(node, "la branche 'else_reactions'")

        return {"valid": len(errors) == 0, "errors": errors}

    def assert_valid(self, workflow: dict) -> None:
        """Lève WorkflowValidationError si le workflow est invalide."""
        report = self.validate(workflow)
        if not report["valid"]:
            raise WorkflowValidationError(report["errors"])
