# RAG-Projekt — Risiken- und Chancenbericht

Reproduktion der Pipeline aus `rag-projekt-debriefing.md`. Handgeschrieben,
kein Framework (LangChain o.ä.) — Transparenz über jeden Parameter.

## Pipeline

```
PDF -> chunking.py -> embed_store.py -> chroma_db/
Frage -> retrieve.py -> generate.py -> Antwort
                         eval.py (Retrieval + Generierung getrennt geprüft)
```

## Setup

1. `pip install -r requirements.txt`
2. `.env.example` nach `.env` kopieren, `OPENAI_API_KEY` eintragen
3. PDF nach `data/risikobericht.pdf` legen (Pfad in `.env` anpassbar über `PDF_PATH`)

## Erstlauf — Überschriften ermitteln

Generische Heading-Erkennung scheitert an PDF-Zeilenumbrüchen (siehe
Debriefing) — deshalb ein bewusster Zwischenschritt:

```
python chunking.py
```

Ohne befüllte `KNOWN_HEADINGS` gibt das den layout-bewusst extrahierten
Volltext aus. Die echten Abschnittstitel ablesen und in `config.py` unter
`KNOWN_HEADINGS` eintragen.

## Danach: Pipeline laufen lassen

```
python chunking.py       # jetzt mit befüllten KNOWN_HEADINGS
python embed_store.py    # embeddet + speichert in Chroma
python generate.py       # Beispiel-Query, Antwort mit Zitat
python eval.py           # eigene Testfragen in TEST_QUESTIONS eintragen
```

## Cloud-Deployment

Containerisiert über `Dockerfile` + `docker-compose.yml`, API-Layer in
`main.py` (FastAPI, `POST /ask`). Die explizite IaaS/PaaS/gehosteter-Vector-
Dienst-Entscheidung inkl. Kriterien-Matrix steht in
`DEPLOYMENT-ENTSCHEIDUNG.md`.

```
docker compose build
docker compose up
curl -X POST localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Hat BMW Marktrisiken?"}'
```

## CI/CD (GitHub Actions)

`.github/workflows/ci.yml`, drei Stufen, jede nur bei Erfolg der vorherigen:

1. **test** — Syntax-Check, Lint (`ruff`), `pytest` gegen `tests/test_health.py`
   (bewusst nur `/health`, kein `/ask` — der bräuchte einen echten API-Key
   und eine befüllte Chroma-DB, beides nicht Teil des Repos).
2. **docker-smoke-test** — baut das Image, startet den Container, prüft
   `/health` per `curl`. Genau dieser Schritt hätte den echten
   `PermissionError` (siehe Deployment-Doku) sofort in CI aufgedeckt.
3. **publish** — nur bei Push auf `main`: Image nach `ghcr.io` gepusht,
   getaggt mit `latest` und dem Commit-SHA. Nutzt den von Actions
   automatisch bereitgestellten `GITHUB_TOKEN`, kein eigenes Secret nötig.

Lokal für Dev-Dependencies (Tests/Lint): `pip install -r requirements-dev.txt`.
