"""
Schritt 4: Retrieved Chunks + strikter Grounding-Prompt -> LLM-Antwort.

Architekturentscheidung: striktes System-Prompt (nur Excerpts nutzen,
explizite Verweigerung, Zitatpflicht) — direkt aus dem Erfolgskriterium
"genaue Fakten, keine Halluzination" abgeleitet.
"""
from openai import OpenAI

from config import OPENAI_API_KEY, GENERATION_MODEL
from retrieve import retrieve

client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """Du beantwortest Fragen ausschließlich auf Basis der bereitgestellten \
Auszüge aus dem Risiken- und Chancenbericht.

Regeln:
1. Nutze NUR die Informationen in den Auszügen. Kein Weltwissen, keine Vermutungen.
2. Wenn die Antwort nicht in den Auszügen steht, sag das explizit: \
"Das ist in den bereitgestellten Auszügen nicht enthalten." Erfinde nichts.
3. Belege jede Aussage mit dem Abschnittstitel des Auszugs, aus dem sie stammt.
"""


def answer(query: str) -> dict:
    hits = retrieve(query)
    context = "\n\n".join(
        f"[Auszug aus: {h['title']}]\n{h['text']}" for h in hits
    )

    response = client.chat.completions.create(
        model=GENERATION_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Auszüge:\n\n{context}\n\nFrage: {query}"},
        ],
        temperature=0,
    )

    return {
        "query": query,
        "answer": response.choices[0].message.content,
        "retrieved": hits,  # für getrennte Retrieval-Diagnose in eval.py
    }


if __name__ == "__main__":
    result = answer("Wie hoch ist das Liquiditätsrisiko?")
    print(result["answer"])
