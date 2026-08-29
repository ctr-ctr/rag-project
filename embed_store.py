"""
Schritt 2: Chunks -> Embeddings -> Chroma (lokal, persistent).

Architekturentscheidungen:
- OpenAI text-embedding-3-small: Pragmatismus fürs Lernziel, nicht
  ML-Infrastruktur-Tiefe (kein selbst gehostetes Embedding-Modell).
- Chroma statt Pinecone/Weaviate: Nähe zu einem realistischen RAG-Stack,
  eingebaute Metadaten-Unterstützung, kein zusätzlicher Managed-Service nötig.
"""
from openai import OpenAI
import chromadb

from config import OPENAI_API_KEY, EMBEDDING_MODEL, CHROMA_DIR, COLLECTION_NAME
from chunking import build_chunks

client = OpenAI(api_key=OPENAI_API_KEY)


def embed(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [d.embedding for d in response.data]


def build_and_store():
    chunks = build_chunks()
    print(f"{len(chunks)} Chunks erzeugt, embedde jetzt...")

    embeddings = embed([c["text"] for c in chunks])

    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    # Falls die Collection schon existiert, sauber neu aufbauen
    try:
        chroma_client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = chroma_client.create_collection(COLLECTION_NAME)

    collection.add(
        ids=[f"chunk-{i}" for i in range(len(chunks))],
        embeddings=embeddings,
        documents=[c["text"] for c in chunks],
        metadatas=[{"title": c["title"]} for c in chunks],
    )
    print(f"{len(chunks)} Chunks in Chroma gespeichert unter '{CHROMA_DIR}'.")


if __name__ == "__main__":
    build_and_store()
