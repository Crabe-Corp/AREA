import time
import sys
from pathlib import Path

sys.path.insert(0,
    str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

try:
    from src.main import app
except (ImportError, AttributeError):
    from fastapi import FastAPI
    app = FastAPI()

client = TestClient(app)


def test_about():
    """
    Vérifie la conformité de l'endpoint /about.json avec les spécifications AREA :
    1. Réponse HTTP 200
    2. Présence des clés 'client' et 'server'
    3. 'client.host' contient l'IP du client
    4. 'server.current_time' est un timestamp UNIX en secondes (entier)
    5. 'server.services' contient la liste des services avec leurs actions et réactions
    """
    response = client.get("/about.json")
    assert response.status_code == 200, f"Le endpoint /about.json doit renvoyer 200, reçu: {response.status_code}"

    data = response.json()

    assert "client" in data, "La clé racine 'client' est manquante dans /about.json"
    assert "server" in data, "La clé racine 'server' est manquante dans /about.json"

    # 2. Vérification de la partie Client
    client_info = data["client"]
    assert "host" in client_info, "La clé 'host' est manquante dans client"
    assert isinstance(client_info["host"], str), "'client.host' doit être une chaîne de caractères (IP)"
    assert len(client_info["host"]) > 0, "'client.host' ne doit pas être vide"

    # 3. Vérification de la partie Server
    server_info = data["server"]
    assert "current_time" in server_info, "La clé 'current_time' est manquante dans server"
    assert isinstance(server_info["current_time"], int), "'server.current_time' doit être un int (secondes)"
    
    current_time_now = int(time.time())
    assert abs(server_info["current_time"] - current_time_now) < 10, "L'heure serveur n'est pas synchronisée"

    assert "services" in server_info, "La clé 'services' est manquante dans server"
    services = server_info["services"]
    assert isinstance(services, list), "'server.services' doit être une liste"
    assert len(services) >= 1, "La liste des services ne doit pas être vide"

    for service in services:
        assert "name" in service, "Chaque service doit avoir un 'name'"
        assert "actions" in service, f"Le service '{service.get('name')}' doit avoir une liste 'actions'"
        assert "reactions" in service, f"Le service '{service.get('name')}' doit avoir une liste 'reactions'"
        assert isinstance(service["actions"], list), f"'actions' dans {service.get('name')} doit être une liste"
        assert isinstance(service["reactions"], list), f"'reactions' dans {service.get('name')} doit être une liste"

        for action in service["actions"]:
            assert "name" in action, "Une action doit avoir un 'name'"
            assert "description" in action, "Une action doit avoir une 'description'"

        for reaction in service["reactions"]:
            assert "name" in reaction, "Une réaction doit avoir un 'name'"
            assert "description" in reaction, "Une réaction doit avoir une 'description'"
