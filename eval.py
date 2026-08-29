"""
Schritt 5: Evaluation — bewusst getrennte Retrieval- und Generierungs-Diagnose.

Der Grund, warum das wichtig ist (siehe Debriefing, "Liquidity-Testfall"):
Retrieval kann den richtigen Chunk finden UND die Generierung trotzdem
verweigern (oder umgekehrt: falscher Chunk, aber plausibel klingende Antwort).
Nur getrennte Metriken zeigen, WO im Pipeline der Fehler liegt.

Ersetze TEST_QUESTIONS durch Fragen zu deinem eigenen Dokument — pro Frage
den erwarteten Abschnittstitel eintragen, dann zeigt der Report automatisch,
ob Retrieval den richtigen Chunk an Position 1 gefunden hat.
"""
from generate import answer

TEST_QUESTIONS = [
    # (Frage, erwarteter Abschnittstitel oder None = Verweigerung erwartet)
    # Erwartungen korrigiert nach 1. Eval-Lauf: die Titel kommen aus den
    # echten Section-Matches in chunking.py, nicht aus Modell-Raten - die
    # urspruengliche Zuordnung war zu grob (siehe Chat).
    ("Hat BMW Marktrisiken?", "Macroeconomic risks and opportunities"),
    ("Gibt es rechtliche Risiken?", "Financial risks and opportunities"),
    ("Was ist das EBIT von BMW?", None),  # Finanzkennzahl, nicht im Risikoabschnitt -> Verweigerung erwartet
    ("Wie hoch ist der Free Cash Flow?", None),  # dito
]


def run_eval():
    retrieval_hits = 0
    generation_refusals = 0

    for query, expected_title in TEST_QUESTIONS:
        result = answer(query)
        top_hit_title = result["retrieved"][0]["title"] if result["retrieved"] else None
        retrieval_ok = top_hit_title == expected_title
        retrieval_hits += retrieval_ok

        refused = "nicht enthalten" in result["answer"].lower()
        generation_refusals += refused

        print(f"Frage: {query}")
        print(f"  Retrieval : {'OK' if retrieval_ok else 'MISS'} "
              f"(Top-Chunk: {top_hit_title}, erwartet: {expected_title})")
        print(f"  Generierung: {'VERWEIGERT' if refused else 'beantwortet'}")
        print(f"  Antwort: {result['answer'][:150]}...\n")

    n = len(TEST_QUESTIONS)
    print("--- Zusammenfassung ---")
    print(f"Retrieval-Trefferquote:   {retrieval_hits}/{n}")
    print(f"Generierungs-Verweigerungen: {generation_refusals}/{n}")


if __name__ == "__main__":
    run_eval()
