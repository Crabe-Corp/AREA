import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.engine.interpolator import Interpolator, InterpolationError


def test_extract_variables():
    """Extrait correctement toutes les références {{ scope.key }} d'une chaîne."""
    interpolator = Interpolator()
    template = "Bonjour {{ trigger.name }}, alerte {{ trigger.level }} sur {{ node_1.host }} !"
    variables = interpolator.extract_variables(template)

    assert len(variables) == 3
    assert variables[0] == {"raw": "{{ trigger.name }}", "scope": "trigger", "key": "name"}
    assert variables[1] == {"raw": "{{ trigger.level }}", "scope": "trigger", "key": "level"}
    assert variables[2] == {"raw": "{{ node_1.host }}", "scope": "node_1", "key": "host"}


def test_interpolate_string_success():
    """Remplace les variables par leurs valeurs réelles depuis le contexte."""
    interpolator = Interpolator()
    template = "Ticket reçu de {{ trigger.from }} : {{ trigger.subject }}"
    context = {
        "trigger": {
            "from": "alice@epitech.eu",
            "subject": "Demande urgente de support",
        }
    }

    assert (
        interpolator.interpolate_string(template, context)
        == "Ticket reçu de alice@epitech.eu : Demande urgente de support"
    )


def test_interpolate_missing_key_raises_error():
    """En mode strict, une clé manquante lève une InterpolationError déterministe."""
    interpolator = Interpolator()
    context = {"trigger": {"existing_key": "ok"}}

    with pytest.raises(InterpolationError):
        interpolator.interpolate_string("Valeur : {{ trigger.unknown_key }}", context, strict=True)


def test_interpolate_blocks_code_injection_and_dunders():
    """Rejette toute tentative d'injection de code ou d'accès à des attributs spéciaux."""
    interpolator = Interpolator()
    context = {"trigger": {"safe_key": "hello"}}

    # 1. Tentative d'exécution de fonction / code Python
    with pytest.raises(InterpolationError):
        interpolator.interpolate_string("{{ __import__('os').system('ls') }}", context, strict=True)

    # 2. Accès attribut dunder __class__
    with pytest.raises(InterpolationError):
        interpolator.interpolate_string("{{ trigger.__class__ }}", context, strict=True)

    # 3. Syntaxe imbriquée / appel de méthode
    with pytest.raises(InterpolationError):
        interpolator.interpolate_string("{{ trigger.safe_key.upper() }}", context, strict=True)


def test_interpolate_object_recursively():
    """Résout récursivement les variables dans les dicts et listes imbriqués."""
    interpolator = Interpolator()
    params = {
        "channel": "general",
        "tags": ["#urgent", "{{ trigger.priority }}"],
        "metadata": {
            "sender": "{{ trigger.from }}",
            "count": 42,
        },
    }
    context = {"trigger": {"priority": "P1", "from": "ops@company.com"}}

    resolved = interpolator.interpolate_object(params, context)

    assert resolved["channel"] == "general"
    assert resolved["tags"] == ["#urgent", "P1"]
    assert resolved["metadata"]["sender"] == "ops@company.com"
    assert resolved["metadata"]["count"] == 42
