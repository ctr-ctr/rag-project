# Cloud-Deployment-Mini-Projekt: IaaS vs. PaaS vs. gehosteter Vector-Dienst

Fortsetzung von `rag-projekt-debriefing.md` — jetzt containerisiert (siehe
`Dockerfile`, `docker-compose.yml`, `main.py`) und bewusst zwischen
Hosting-Optionen entschieden. Ziel: eine reale Architekturentscheidung mit
Kriterien durchdenken, nicht nur "es läuft".

## Rahmenannahme

Zwei Szenarien, weil die Antwort je nach Kontext unterschiedlich ausfällt —
das ist der eigentliche Punkt der Übung:

- **Szenario A (dieses Projekt):** Ein-Personen-Proof-of-Concept, keine
  externen Nutzer, keine regulatorischen Pflichten.
- **Szenario B (Transferfall):** dieselbe Pipeline als internes Tool bei
  einem regulierten Finanzinstitut (BaFin/EZB-Aufsicht) — z. B. ein Team
  fragt einen internen Risikobericht per Chat ab.

Szenario B ist relevant, weil es die Art Trade-off zeigt, die in einem
Cloud-Architektur-Interview tatsächlich gefragt wird: nicht "was ist
technisch am schnellsten", sondern "was ist unter Kontroll-/Compliance-
Zwängen vertretbar".

## Layer 1: Compute-Hosting für die API

| Kriterium | IaaS (VM, Docker selbst betrieben) | PaaS (z. B. Cloud Run / App Service / App Runner) |
|---|---|---|
| Time-to-Market | langsam — OS-Patching, Netzwerk, Scaling-Logik selbst bauen | schnell — Image pushen, Rest übernimmt der Dienst |
| Betriebsaufwand | hoch, dauerhaft (Patches, Monitoring, Autoscaling selbst) | niedrig — Anbieter übernimmt Infrastruktur-Layer |
| Kontrolle | voll — bis auf Kernel-Ebene | eingeschränkt — nur Container-Interface, kein Host-Zugriff |
| Kosten | fix (Instanz läuft, auch im Leerlauf) | nutzungsbasiert (skaliert mit Traffic, auch auf 0 bei Cloud Run) |
| Compliance-Hebel | volle Kontrolle über Netzwerksegmentierung, Logging, Standort | abhängig vom Anbieter-Vertrag, meist aber EU-Regionen wählbar |
| Vendor-Lock-in | gering (Docker läuft überall) | höher (Deployment-Mechanik anbieterspezifisch) |

**Szenario A:** PaaS (Cloud Run o. ä.) — Ein-Personen-Projekt, kein
Betriebsteam, Traffic quasi null. Der Betriebsaufwand von IaaS steht in
keinem Verhältnis zum Nutzen.

**Szenario B:** PaaS bleibt vertretbar, *wenn* der Anbieter vertraglich
EU-Data-Residency und Auditierbarkeit zusichert (Standard bei den großen
Hyperscalern in der EU-Region) — reine IaaS wäre hier Overengineering, nicht
automatisch "sicherer". Der Compliance-Hebel liegt weniger in IaaS-vs-PaaS
als in Vertragsgestaltung (Auslagerungsvertrag, Sub-Dienstleister-Kette,
Prüfrechte) — das ist der Punkt, den man im Interview nennen sollte, statt
reflexhaft "IaaS = sicherer" zu sagen.

## Layer 2: Vector Store

| Kriterium | Self-hosted Chroma (Volume/Container) | Gehosteter Vector-Dienst (z. B. Pinecone, Qdrant Cloud, Azure AI Search) |
|---|---|---|
| Datenkontrolle | Daten verlassen die eigene Infrastruktur nie | Embeddings + Chunk-Text liegen bei einem Drittanbieter |
| Betriebsaufwand | Backup, Skalierung, Hochverfügbarkeit selbst lösen | managed — Skalierung, Replikation inklusive |
| Time-to-Market | sofort (bereits gebaut) | Migration nötig (Client-Wechsel in `embed_store.py`/`retrieve.py`) |
| Kosten | nur Storage/Compute des eigenen Hosts | zusätzliche laufende Servicekosten |
| Compliance-Hebel | kein Sub-Dienstleister, keine Datenübertragung an Dritte | zusätzlicher Auslagerungsvertrag nötig — bei BaFin-regulierten Instituten prüfpflichtig |

**Szenario A:** Self-hosted Chroma — kein Grund, für einen einzelnen Nutzer
einen zusätzlichen Managed-Dienst einzukaufen.

**Szenario B:** Self-hosted bleibt die vorsichtigere Standardwahl, *solange*
das Datenvolumen klein genug ist, dass Chroma es ohne Cluster stemmt. Der
Vector Store enthält hier nicht nur öffentliche Berichtsdaten, sondern
könnte bei anderen Dokumenten sensible interne Informationen enthalten —
ein zusätzlicher Dritter in der Kette ist ein zusätzlicher Prüfpunkt für die
Auslagerungs-Governance. Erst bei echtem Skalierungsbedarf (Millionen
Chunks, Hochverfügbarkeits-Anforderung) würde sich der Wechsel zu einem
Managed-Dienst lohnen — dann mit demselben Auslagerungs-Pruefprozess wie bei
jedem anderen Sub-Dienstleister.

## Architektur-Entscheidung, die im Code steckt

Im `Dockerfile` bewusst umgesetzt: **Indexierung (`embed_store.py`) und
Serving (`main.py`) sind getrennte Lebenszyklen.** Der Index wird offline/
on-demand gebaut und als Volume gemountet, nicht bei jedem Image-Build neu
erzeugt. Gründe: (1) API-Key gehört nicht in ein Image, das man weitergibt;
(2) kein wiederholter Embedding-Kauf bei jedem Deploy, obwohl sich das
Dokument nicht geändert hat; (3) saubere Trennung Batch- vs. Online-System —
genau die Art Entscheidung, die in Enterprise-Architecture-Reviews geprüft
wird.

## Offene nächste Schritte (bewusst nicht umgesetzt, nur benannt)

- CI/CD-Pipeline (Build + Push bei jedem Commit)
- Auth vor `/ask` (aktuell offen erreichbar — für Szenario B ein Blocker,
  kein "nice-to-have")
- Monitoring/Logging der Antworten (v. a. der Verweigerungsfälle — siehe
  `eval.py`) für Drift-Erkennung, falls das Basisdokument sich ändert
- Rate Limiting, da jede Anfrage OpenAI-Kosten auslöst

## Wie man das baut/testet (auf dem eigenen Rechner mit Docker Desktop)

```
docker compose build
docker compose up
curl -X POST localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Hat BMW Marktrisiken?"}'
```

Voraussetzung: `chroma_db/` existiert bereits lokal (aus `embed_store.py`),
`.env` mit `OPENAI_API_KEY` liegt im Projektordner.

*Hinweis: In der Sandbox, in der dieses Projekt gebaut wurde, lief kein
Docker-Daemon — Dockerfile/Compose sind syntaktisch geprüft, aber nicht
selbst gebaut. Ein realer `docker compose build` auf dem eigenen Rechner
ist der eigentliche Verifikationsschritt.*
