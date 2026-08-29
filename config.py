"""
Zentrale Konfiguration — Werte entsprechen den Architekturentscheidungen
aus dem Original-Projekt (siehe rag-projekt-debriefing.md).
"""
import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# --- Pfade ---
PDF_PATH = os.getenv("PDF_PATH", "data/risikobericht.pdf")
CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "risikobericht"

# --- Chunking ---
CHUNK_SIZE_TOKENS = 500
CHUNK_OVERLAP_TOKENS = 50  # 10% von 500

# Bekannte Überschriften des Dokuments — bewusst hartcodiert statt generisch
# erkannt (siehe Debriefing: generische Heuristiken scheitern an PDF-
# Zeilenumbrüchen und geklebten Überschriften). Vor dem ersten Lauf mit den
# echten Überschriften deines PDFs befüllen, z.B. durch einmaliges Ausdrucken
# von `extract_raw_text()` und manuelles Abgleichen.
KNOWN_HEADINGS = [
    "MATERIAL RISKS AND OPPORTUNITIES",
    "Macroeconomic risks and opportunities",
    "Strategic and sector-specific risks and opportunities",
    "Risks and opportunities relating to operations",
    "Financial risks and opportunities",
    "Risk management system in the Financial Services segment",
    "SUMMARY AND OUTLOOK",
]

# --- Embedding & Generation ---
EMBEDDING_MODEL = "text-embedding-3-small"
GENERATION_MODEL = "gpt-4o-mini"

# --- Retrieval ---
TOP_K = 5
