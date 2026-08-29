"""
Schritt 3: Nutzerfrage -> Embedding -> Top-k Chunks aus Chroma.

Architekturentscheidung: top_k=5, L2-Distanz (Chroma-Default) — bei kleinem
Corpus ein günstiges Recall-Sicherheitsnetz (lieber einen Chunk zu viel als
zu wenig, Generierung filtert im nächsten Schritt über den Grounding-Prompt).
"""
from config import CHROMA_DIR, COLLECTION_NAME, TOP_K
from embed_store import embed
import chromadb


def retrieve(query: str, top_k: int = TOP_K) -> list[dict]:
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = chroma_client.get_collection(COLLECTION_NAME)

    query_embedding = embed([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
    )

    hits = []
    for doc, meta, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        hits.append({"text": doc, "title": meta["title"], "distance": distance})
    return hits


if __name__ == "__main__":
    query = "Wie hoch ist das Liquiditätsrisiko?"
    for hit in retrieve(query):
        print(f"[{hit['distance']:.4f}] {hit['title']}")
