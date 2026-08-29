"""
Bewusst minimaler Smoke-Test fuer CI: prueft nur /health.

Grund, warum /ask hier NICHT getestet wird: das braucht einen echten
OPENAI_API_KEY (Kosten pro Pipeline-Lauf) und eine bereits befuellte
Chroma-DB (chroma_db/ ist gitignored, existiert in einem frischen CI-
Checkout nicht). /health importiert main.py und damit die ganze Kette
(generate -> retrieve -> embed_store -> config) mit, prueft also trotzdem,
dass die App fehlerfrei startet -- nur ohne einen echten API-Call.
"""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
