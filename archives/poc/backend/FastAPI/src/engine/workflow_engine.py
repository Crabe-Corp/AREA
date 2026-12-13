# src/engine/workflow_engine.py
from src.engine.interpolator import Interpolator


class WorkflowEngine:
    def __init__(self, workflows: list = None):
        """Initialise le moteur avec une liste de workflows (en mémoire ou BDD)."""
        self.workflows = workflows or []
        self.interpolator = Interpolator()

    def verify_workflow(self, workflow: dict, trigger: dict) -> bool:
        """Vérifie si le trigger reçu correspond aux critères d'abonnement du workflow."""
        workflow_trigger = workflow.get("trigger", {})

        if workflow_trigger.get("service") != trigger.get("service"):
            return False

        if workflow_trigger.get("action") != trigger.get("action"):
            return False

        params = workflow_trigger.get("parameters", {})
        if "from" in params and params["from"] != trigger.get("from"):
            return False

        return True

    def define_workflow(self, trigger: dict) -> dict | None:
        """Parcourt tous les workflows pour trouver celui qui doit réagir à ce trigger."""
        for workflow in self.workflows:
            if self.verify_workflow(workflow, trigger):
                return workflow
        return None

    def evaluate_condition(self, condition: dict, context: dict) -> dict:
        """Évalue une condition de manière déterministe (zéro eval)."""
        left_raw = str(condition.get("left_operand", ""))
        resolved_left = self.interpolator.interpolate_string(
            left_raw, context, strict=True
        )
        operator = condition.get("operator")
        right = condition.get("right_operand")

        if operator == "equals":
            result = resolved_left.strip().lower() == str(right).strip().lower()
        elif operator == "not_equals":
            result = resolved_left.strip().lower() != str(right).strip().lower()
        elif operator == "contains":
            result = str(right).lower() in resolved_left.lower()
        elif operator == "not_contains":
            result = str(right).lower() not in resolved_left.lower()
        elif operator == "greater_than":
            result = float(resolved_left) > float(right)
        elif operator == "less_than":
            result = float(resolved_left) < float(right)
        elif operator == "is_empty":
            result = resolved_left == ""
        elif operator == "is_not_empty":
            result = resolved_left != ""
        else:
            raise ValueError(f"Opérateur de condition inconnu : '{operator}'")

        return {
            "operator": operator,
            "resolved_left": resolved_left,
            "right_operand": right,
            "result": result,
        }

    def _execute_reaction(
        self, reaction: dict, context: dict, steps: list, logs: list
    ) -> None:
        """Exécute une réaction unitaire avec ses paramètres interpolés de façon sécurisée."""
        resolved_params = self.interpolator.interpolate_object(
            reaction.get("parameters", {}), context, strict=True
        )
        service = reaction.get("service")
        reaction_name = reaction.get("reaction")

        summary = (
            resolved_params.get("content")
            or resolved_params.get("message")
            or resolved_params.get("title")
            or str(resolved_params)
        )

        # Sortie simulée disponible pour les nœuds suivants via {{ node_id.cle }}
        simulated_output = {"delivered": True}
        if reaction_name == "create_calendar_event":
            simulated_output["event_id"] = "evt_simulated_123"

        if reaction.get("id"):
            context[reaction["id"]] = simulated_output

        steps.append(
            {
                "id": reaction.get("id"),
                "service": service,
                "reaction": reaction_name,
                "input_resolved": resolved_params,
                "output": simulated_output,
                "success": True,
            }
        )
        logs.append(f"Réaction [{service}.{reaction_name}] exécutée : {summary}")

    def run(self, trigger_payload: dict) -> dict:
        """Reçoit l'événement brut, trouve le bon workflow et exécute :

        1. La chaîne linéaire (linear_reactions)
        2. L'éventuelle condition IF / ELSE (max 1, 2 branches terminales sans fusion)
        """
        matched_workflow = self.define_workflow(trigger_payload)

        if not matched_workflow:
            return {
                "success": False,
                "message": (
                    "Aucun workflow ne correspond au trigger pour le service"
                    f" '{trigger_payload.get('service')}'"
                ),
            }

        context = {"trigger": trigger_payload}
        steps = []
        logs = []

        # 1. Exécution des réactions linéaires
        for reaction in matched_workflow.get("linear_reactions", []):
            self._execute_reaction(reaction, context, steps, logs)

        # 2. Exécution de la branche conditionnelle (IF / ELSE) si définie
        condition_evaluated = None
        condition_node = matched_workflow.get("condition_node")

        if condition_node:
            condition_evaluated = self.evaluate_condition(
                condition_node.get("condition", {}), context
            )

            if condition_evaluated["result"]:
                branch_reactions = condition_node.get("then_reactions", [])
                logs.append(
                    f"Condition VRAIE -> Exécution de la branche THEN"
                    f" ({len(branch_reactions)} réaction(s))"
                )
            else:
                branch_reactions = condition_node.get("else_reactions", [])
                logs.append(
                    f"Condition FAUSSE -> Exécution de la branche ELSE"
                    f" ({len(branch_reactions)} réaction(s))"
                )

            for reaction in branch_reactions:
                self._execute_reaction(reaction, context, steps, logs)

        return {
            "success": True,
            "workflow_name": matched_workflow.get("name"),
            "total_steps_executed": len(steps),
            "condition_evaluated": condition_evaluated,
            "steps": steps,
            "logs": logs,
        }
