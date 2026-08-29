# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Architekturentscheidung: Index-Aufbau (embed_store.py) passiert NICHT hier
# im Build. Gruende: (1) braucht den OPENAI_API_KEY -> Secrets gehoeren nicht
# in ein Image, das man weiterreicht/pusht; (2) jeder Build wuerde erneut
# Embedding-Kosten verursachen, obwohl sich das Dokument nicht geaendert hat;
# (3) sauberere Trennung Batch-Indexierung (offline, einmalig/on-demand) vs.
# Online-Serving (die eigentliche API) -- zwei unterschiedliche Lebenszyklen.
# chroma_db/ kommt daher zur Laufzeit als Volume rein (siehe docker-compose.yml).

WORKDIR /app

# Dependencies zuerst kopieren -> Docker-Layer-Cache greift, solange sich
# requirements.txt nicht aendert (Code-Aenderungen erzwingen keinen Re-Install).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./

# Die .py-Dateien kommen vom Host mit restriktiven Rechten (rw-------,
# nur fuer den Owner lesbar) -- COPY uebernimmt das 1:1 ins Image. Ohne
# diesen chmod kann der spaetere Nicht-Root-User sie nicht mal lesen
# (PermissionError beim Start). Explizit vor dem User-Wechsel setzen.
RUN chmod -R a+rX /app

# Kein Root-User im Container (Least Privilege).
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
