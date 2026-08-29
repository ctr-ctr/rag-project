"""
Schritt 1: PDF -> hierarchische Chunks.

Architekturentscheidungen (siehe Debriefing):
- pymupdf statt pypdf: mehrspaltiges Layout braucht layout-bewusste Extraktion
  (page.get_text("blocks") statt reinem Fließtext).
- Hierarchisches Chunking: harte Abschnittsgrenzen (KNOWN_HEADINGS) zuerst,
  danach Sub-Split bei Überlänge — vermeidet "semantische Verdünnung"
  (ein Chunk, der zwei unabhängige Themen vermischt).
- Abschnittstitel wird in den Chunk-Text eingebettet, weil kurze Chunks sonst
  ohne Kontext für sinnvolle Embeddings dastehen.
"""
import re
import fitz  # pymupdf
import tiktoken

from config import PDF_PATH, KNOWN_HEADINGS, CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS

encoder = tiktoken.get_encoding("cl100k_base")


def n_tokens(text: str) -> int:
    return len(encoder.encode(text))


def extract_raw_text(pdf_path: str = PDF_PATH) -> str:
    """Extrahiert Volltext blockweise (layout-bewusst), Seiten mit \\f getrennt.
    Zum einmaligen Anschauen, um KNOWN_HEADINGS in config.py zu befüllen."""
    doc = fitz.open(pdf_path)
    pages = []
    for page in doc:
        blocks = page.get_text("blocks")
        # Blocks nach vertikaler Position sortieren (Layout-Reihenfolge)
        blocks.sort(key=lambda b: (round(b[1], 1), b[0]))
        pages.append("\n".join(b[4].strip() for b in blocks if b[4].strip()))
    return "\f".join(pages)


def split_into_sections(full_text: str, headings: list[str] = KNOWN_HEADINGS) -> list[dict]:
    """Teilt den Volltext an den bekannten Überschriften (Regex-Suche im
    Volltext, nicht positionsbasiert — robuster gegen Zeilenumbrüche)."""
    if not headings:
        raise ValueError(
            "KNOWN_HEADINGS ist leer. Erst extract_raw_text() ausgeben lassen, "
            "die echten Abschnittstitel ablesen und in config.py eintragen."
        )

    # Fundstellen aller Überschriften im Text sammeln
    matches = []
    for heading in headings:
        pattern = re.escape(heading)
        for m in re.finditer(pattern, full_text):
            matches.append((m.start(), heading))
    matches.sort(key=lambda x: x[0])

    if not matches:
        raise ValueError("Keine der KNOWN_HEADINGS wurde im Dokument gefunden.")

    sections = []
    for i, (start, heading) in enumerate(matches):
        end = matches[i + 1][0] if i + 1 < len(matches) else len(full_text)
        body = full_text[start + len(heading):end].strip()
        sections.append({"title": heading, "text": body})
    return sections


def sub_split(section: dict, chunk_size: int = CHUNK_SIZE_TOKENS,
              overlap: int = CHUNK_OVERLAP_TOKENS) -> list[dict]:
    """Teilt einen Abschnitt bei Überlänge in überlappende Sub-Chunks.
    Der Abschnittstitel wird jedem Sub-Chunk vorangestellt (Kontext fürs Embedding)."""
    tokens = encoder.encode(section["text"])
    if len(tokens) <= chunk_size:
        return [{
            "title": section["title"],
            "text": f"[{section['title']}]\n{section['text']}",
        }]

    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(tokens), step):
        piece = encoder.decode(tokens[start:start + chunk_size])
        chunks.append({
            "title": section["title"],
            "text": f"[{section['title']}]\n{piece}",
        })
        if start + chunk_size >= len(tokens):
            break
    return chunks


def build_chunks(pdf_path: str = PDF_PATH) -> list[dict]:
    full_text = extract_raw_text(pdf_path)
    sections = split_into_sections(full_text)
    chunks = []
    for section in sections:
        chunks.extend(sub_split(section))
    return chunks


if __name__ == "__main__":
    # Erstlauf: Volltext ausgeben, um KNOWN_HEADINGS zu befüllen.
    if not KNOWN_HEADINGS:
        print(extract_raw_text())
        print("\n\n--- KNOWN_HEADINGS in config.py befüllen, dann erneut ausführen. ---")
    else:
        result = build_chunks()
        print(f"{len(result)} Chunks erzeugt.\n")
        for c in result[:3]:
            print(f"--- {c['title']} ---\n{c['text'][:200]}...\n")
